import re
import uuid
from dataclasses import dataclass, field

from bs4 import BeautifulSoup


@dataclass
class ExtractedEntity:
    entity_type: str
    name: str
    text: str
    confidence: float = 1.0
    heading_parent: str | None = None  # Track which heading this entity belongs to


@dataclass
class ExtractedRelationship:
    source_index: int
    target_index: int
    relationship_type: str


CTA_PATTERNS = [
    "get started", "sign up", "learn more", "contact", "try",
    "buy", "subscribe", "start", "join", "register", "download",
    "request", "book", "schedule", "free trial", "demo",
    "order", "shop", "add to cart", "enroll",
]

PRICE_PATTERN = re.compile(
    r"(?:\$|USD|EUR|GBP|£|€)\s*\d+(?:[.,]\d{1,2})?|"
    r"\d+(?:[.,]\d{1,2})?\s*(?:\$|USD|EUR|GBP|£|€)|"
    r"\d+(?:[.,]\d{1,2})?\s*/\s*(?:mo(?:nth)?|yr|year|week|day|annually)",
    re.IGNORECASE,
)

TESTIMONIAL_CLASSES = [
    "testimonial", "quote", "review", "customer-quote",
    "client-quote", "feedback", "endorsement",
]

FEATURE_SECTION_CLASSES = [
    "feature", "benefit", "capability", "highlights",
    "what-we-offer", "services", "why-choose",
]

STAT_PATTERN = re.compile(
    r"\b\d+(?:[.,]\d+)?(?:\s*[%+KkMmBb]|\s*(?:percent|million|billion|thousand))?\b"
)


class EntityExtractor:
    """Extracts content entities from HTML using heuristics."""

    def extract(
        self, html: str, page_url: str, page_title: str | None = None
    ) -> tuple[list[ExtractedEntity], list[ExtractedRelationship]]:
        """
        Extract entities and relationships from HTML content.

        Returns:
            Tuple of (entities, relationships) where relationships reference
            entities by their index in the entities list.
        """
        soup = BeautifulSoup(html, "lxml")
        entities: list[ExtractedEntity] = []
        current_heading: str | None = None
        current_heading_idx: int | None = None

        # Extract headings
        for level in range(1, 7):
            tag_name = f"h{level}"
            for heading_tag in soup.find_all(tag_name):
                text = heading_tag.get_text(strip=True)
                if text:
                    entity = ExtractedEntity(
                        entity_type="heading",
                        name=text[:200],
                        text=text,
                        confidence=0.95,
                    )
                    entities.append(entity)

        # Extract product from page title and nav
        if page_title:
            entities.append(ExtractedEntity(
                entity_type="product",
                name=page_title[:200],
                text=page_title,
                confidence=0.8,
            ))

        nav = soup.find("nav")
        if nav:
            for link in nav.find_all("a"):
                link_text = link.get_text(strip=True)
                if link_text and len(link_text) > 1 and len(link_text) < 100:
                    entities.append(ExtractedEntity(
                        entity_type="product",
                        name=link_text[:200],
                        text=link_text,
                        confidence=0.5,
                    ))

        # Extract meta description as a description entity
        meta_tag = soup.find("meta", attrs={"name": "description"})
        if meta_tag and meta_tag.get("content", "").strip():
            desc = meta_tag["content"].strip()
            entities.append(ExtractedEntity(
                entity_type="description",
                name=desc[:80],
                text=desc,
                confidence=0.9,
            ))

        # Extract leading paragraphs as descriptions
        body = soup.find("body")
        if body:
            first_paragraphs = body.find_all("p", limit=3)
            for p in first_paragraphs:
                text = p.get_text(strip=True)
                if text and len(text) > 50:
                    entities.append(ExtractedEntity(
                        entity_type="description",
                        name=text[:80],
                        text=text,
                        confidence=0.6,
                    ))
                    break  # Only take the first substantial paragraph

        # Extract CTAs from buttons and links
        cta_elements = soup.find_all(["button", "a"])
        for el in cta_elements:
            text = el.get_text(strip=True)
            if not text or len(text) > 100:
                continue

            text_lower = text.lower()
            is_cta = any(pattern in text_lower for pattern in CTA_PATTERNS)

            # Also check for CTA-like CSS classes
            classes = " ".join(el.get("class", []))
            if "cta" in classes.lower() or "btn" in classes.lower():
                is_cta = True

            if is_cta:
                entities.append(ExtractedEntity(
                    entity_type="cta",
                    name=text[:200],
                    text=text,
                    confidence=0.85,
                ))

        # Extract features from list items in feature-like sections
        for section in soup.find_all(["section", "div", "ul"]):
            classes = " ".join(section.get("class", [])).lower()
            section_id = (section.get("id") or "").lower()
            is_feature_section = any(
                fc in classes or fc in section_id
                for fc in FEATURE_SECTION_CLASSES
            )

            if is_feature_section:
                for li in section.find_all("li"):
                    text = li.get_text(strip=True)
                    if text and len(text) > 5:
                        entities.append(ExtractedEntity(
                            entity_type="feature",
                            name=text[:200],
                            text=text,
                            confidence=0.75,
                        ))

        # Extract pricing from elements with price patterns
        for el in soup.find_all(string=PRICE_PATTERN):
            parent = el.parent
            if parent:
                context_text = parent.get_text(strip=True)
                if context_text and len(context_text) < 500:
                    match = PRICE_PATTERN.search(context_text)
                    if match:
                        entities.append(ExtractedEntity(
                            entity_type="pricing",
                            name=match.group()[:200],
                            text=context_text[:500],
                            confidence=0.8,
                        ))

        # Extract testimonials from blockquotes and quote-styled elements
        for bq in soup.find_all("blockquote"):
            text = bq.get_text(strip=True)
            if text and len(text) > 10:
                entities.append(ExtractedEntity(
                    entity_type="testimonial",
                    name=text[:80],
                    text=text,
                    confidence=0.9,
                ))

        for el in soup.find_all(class_=True):
            classes = " ".join(el.get("class", [])).lower()
            if any(tc in classes for tc in TESTIMONIAL_CLASSES):
                text = el.get_text(strip=True)
                if text and len(text) > 10:
                    entities.append(ExtractedEntity(
                        entity_type="testimonial",
                        name=text[:80],
                        text=text,
                        confidence=0.7,
                    ))

        # Deduplicate entities by (type, name)
        seen = set()
        unique_entities = []
        for e in entities:
            key = (e.entity_type, e.name)
            if key not in seen:
                seen.add(key)
                unique_entities.append(e)

        entities = unique_entities

        # Build relationships
        relationships = self._infer_relationships(entities, soup)

        return entities, relationships

    def _infer_relationships(
        self,
        entities: list[ExtractedEntity],
        soup: BeautifulSoup,
    ) -> list[ExtractedRelationship]:
        """Infer relationships between entities based on co-occurrence and structure."""
        relationships: list[ExtractedRelationship] = []
        seen_pairs: set[tuple[int, int, str]] = set()

        # Find heading indices
        heading_indices = [
            i for i, e in enumerate(entities) if e.entity_type == "heading"
        ]

        # Heading hierarchy: non-heading entities appearing after a heading
        # get "belongs_to" that heading
        if heading_indices:
            for i, entity in enumerate(entities):
                if entity.entity_type == "heading":
                    continue

                # Find the nearest preceding heading
                nearest_heading_idx = None
                for h_idx in heading_indices:
                    if h_idx < i:
                        nearest_heading_idx = h_idx
                    else:
                        break

                if nearest_heading_idx is not None:
                    pair_key = (i, nearest_heading_idx, "belongs_to")
                    if pair_key not in seen_pairs:
                        seen_pairs.add(pair_key)
                        relationships.append(ExtractedRelationship(
                            source_index=i,
                            target_index=nearest_heading_idx,
                            relationship_type="belongs_to",
                        ))

        # CTA proximity: CTAs near features get "supports" relationship
        cta_indices = [
            i for i, e in enumerate(entities) if e.entity_type == "cta"
        ]
        feature_indices = [
            i for i, e in enumerate(entities)
            if e.entity_type in ("feature", "product", "pricing")
        ]

        for cta_idx in cta_indices:
            for feat_idx in feature_indices:
                pair_key = (cta_idx, feat_idx, "supports")
                if pair_key not in seen_pairs:
                    seen_pairs.add(pair_key)
                    relationships.append(ExtractedRelationship(
                        source_index=cta_idx,
                        target_index=feat_idx,
                        relationship_type="supports",
                    ))

        # Co-occurrence: entities of different types on the same page
        # get "appears_with" (limited to avoid explosion)
        type_groups: dict[str, list[int]] = {}
        for i, e in enumerate(entities):
            type_groups.setdefault(e.entity_type, []).append(i)

        types = list(type_groups.keys())
        for t1_idx in range(len(types)):
            for t2_idx in range(t1_idx + 1, len(types)):
                t1, t2 = types[t1_idx], types[t2_idx]
                # Skip certain combinations to avoid noise
                if t1 == "heading" or t2 == "heading":
                    continue

                for i in type_groups[t1][:5]:  # Limit to avoid quadratic explosion
                    for j in type_groups[t2][:5]:
                        pair_key = (i, j, "appears_with")
                        rev_key = (j, i, "appears_with")
                        if pair_key not in seen_pairs and rev_key not in seen_pairs:
                            seen_pairs.add(pair_key)
                            relationships.append(ExtractedRelationship(
                                source_index=i,
                                target_index=j,
                                relationship_type="appears_with",
                            ))

        return relationships

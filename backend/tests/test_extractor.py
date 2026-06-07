import pytest

from app.services.extractor import EntityExtractor


@pytest.fixture
def extractor():
    return EntityExtractor()


class TestHeadingExtraction:
    def test_extracts_headings(self, extractor):
        html = """
        <html><body>
        <h1>Main Title</h1>
        <h2>Section One</h2>
        <h3>Subsection</h3>
        </body></html>
        """
        entities, _ = extractor.extract(html, "https://example.com")
        headings = [e for e in entities if e.entity_type == "heading"]
        assert len(headings) == 3
        names = [h.name for h in headings]
        assert "Main Title" in names
        assert "Section One" in names
        assert "Subsection" in names

    def test_empty_headings_ignored(self, extractor):
        html = """
        <html><body>
        <h1></h1>
        <h2>Valid Heading</h2>
        </body></html>
        """
        entities, _ = extractor.extract(html, "https://example.com")
        headings = [e for e in entities if e.entity_type == "heading"]
        assert len(headings) == 1
        assert headings[0].name == "Valid Heading"


class TestCTAExtraction:
    def test_extracts_button_ctas(self, extractor):
        html = """
        <html><body>
        <button>Get Started</button>
        <button>Learn More</button>
        <button>Submit</button>
        </body></html>
        """
        entities, _ = extractor.extract(html, "https://example.com")
        ctas = [e for e in entities if e.entity_type == "cta"]
        assert len(ctas) >= 2
        cta_names = [c.name for c in ctas]
        assert "Get Started" in cta_names
        assert "Learn More" in cta_names

    def test_extracts_link_ctas(self, extractor):
        html = """
        <html><body>
        <a href="/signup">Sign up now</a>
        <a href="/about">About Us</a>
        <a href="/trial">Try free for 30 days</a>
        </body></html>
        """
        entities, _ = extractor.extract(html, "https://example.com")
        ctas = [e for e in entities if e.entity_type == "cta"]
        cta_names = [c.name.lower() for c in ctas]
        assert any("sign up" in name for name in cta_names)
        assert any("try" in name for name in cta_names)

    def test_cta_class_detection(self, extractor):
        html = """
        <html><body>
        <a href="/action" class="btn-cta">Do Something</a>
        </body></html>
        """
        entities, _ = extractor.extract(html, "https://example.com")
        ctas = [e for e in entities if e.entity_type == "cta"]
        assert len(ctas) >= 1


class TestFeatureExtraction:
    def test_extracts_features_from_feature_section(self, extractor):
        html = """
        <html><body>
        <section class="features">
            <ul>
                <li>Real-time analytics</li>
                <li>Custom reporting</li>
                <li>Team collaboration</li>
            </ul>
        </section>
        </body></html>
        """
        entities, _ = extractor.extract(html, "https://example.com")
        features = [e for e in entities if e.entity_type == "feature"]
        assert len(features) == 3
        feature_names = [f.name for f in features]
        assert "Real-time analytics" in feature_names

    def test_feature_section_by_id(self, extractor):
        html = """
        <html><body>
        <div id="features">
            <ul>
                <li>Fast deployment</li>
                <li>Scalable infrastructure</li>
            </ul>
        </div>
        </body></html>
        """
        entities, _ = extractor.extract(html, "https://example.com")
        features = [e for e in entities if e.entity_type == "feature"]
        assert len(features) == 2


class TestPricingExtraction:
    def test_extracts_dollar_pricing(self, extractor):
        html = """
        <html><body>
        <div class="pricing">
            <p>Starting at $29/month</p>
            <p>Enterprise plan: $99/month</p>
        </div>
        </body></html>
        """
        entities, _ = extractor.extract(html, "https://example.com")
        pricing = [e for e in entities if e.entity_type == "pricing"]
        assert len(pricing) >= 1

    def test_extracts_various_price_formats(self, extractor):
        html = """
        <html><body>
        <span>$49.99</span>
        <span>USD 100</span>
        </body></html>
        """
        entities, _ = extractor.extract(html, "https://example.com")
        pricing = [e for e in entities if e.entity_type == "pricing"]
        assert len(pricing) >= 1


class TestTestimonialExtraction:
    def test_extracts_blockquotes(self, extractor):
        html = """
        <html><body>
        <blockquote>This product changed our business completely.</blockquote>
        </body></html>
        """
        entities, _ = extractor.extract(html, "https://example.com")
        testimonials = [e for e in entities if e.entity_type == "testimonial"]
        assert len(testimonials) == 1
        assert "changed our business" in testimonials[0].text

    def test_extracts_testimonial_class(self, extractor):
        html = """
        <html><body>
        <div class="testimonial">
            <p>Amazing service, highly recommend to everyone.</p>
        </div>
        </body></html>
        """
        entities, _ = extractor.extract(html, "https://example.com")
        testimonials = [e for e in entities if e.entity_type == "testimonial"]
        assert len(testimonials) >= 1


class TestProductExtraction:
    def test_extracts_product_from_title(self, extractor):
        html = """
        <html><head><title>Square POS</title></head>
        <body><p>Content here</p></body></html>
        """
        entities, _ = extractor.extract(
            html, "https://example.com", page_title="Square POS"
        )
        products = [e for e in entities if e.entity_type == "product"]
        assert len(products) >= 1
        assert any("Square POS" in p.name for p in products)

    def test_extracts_products_from_nav(self, extractor):
        html = """
        <html><body>
        <nav>
            <a href="/payments">Payments</a>
            <a href="/invoices">Invoices</a>
        </nav>
        </body></html>
        """
        entities, _ = extractor.extract(html, "https://example.com")
        products = [e for e in entities if e.entity_type == "product"]
        product_names = [p.name for p in products]
        assert "Payments" in product_names
        assert "Invoices" in product_names


class TestDescriptionExtraction:
    def test_extracts_meta_description(self, extractor):
        html = """
        <html><head>
        <meta name="description" content="The best payment processing platform for small businesses.">
        </head><body></body></html>
        """
        entities, _ = extractor.extract(html, "https://example.com")
        descriptions = [e for e in entities if e.entity_type == "description"]
        assert len(descriptions) >= 1
        assert any("payment processing" in d.text for d in descriptions)

    def test_extracts_leading_paragraph(self, extractor):
        html = """
        <html><body>
        <p>This is a comprehensive guide to modern web development practices and techniques that every developer should know about.</p>
        </body></html>
        """
        entities, _ = extractor.extract(html, "https://example.com")
        descriptions = [e for e in entities if e.entity_type == "description"]
        assert len(descriptions) >= 1


class TestRelationshipInference:
    def test_heading_belongs_to(self, extractor):
        html = """
        <html><body>
        <h1>Our Features</h1>
        <section class="features">
            <ul>
                <li>Fast checkout</li>
            </ul>
        </section>
        </body></html>
        """
        entities, relationships = extractor.extract(html, "https://example.com")
        belongs_to = [r for r in relationships if r.relationship_type == "belongs_to"]
        assert len(belongs_to) >= 1

    def test_cta_supports_feature(self, extractor):
        html = """
        <html><body>
        <section class="features">
            <ul>
                <li>Online payments</li>
            </ul>
        </section>
        <button>Get Started</button>
        </body></html>
        """
        entities, relationships = extractor.extract(html, "https://example.com")
        supports = [r for r in relationships if r.relationship_type == "supports"]
        assert len(supports) >= 1

    def test_appears_with_relationships(self, extractor):
        html = """
        <html><body>
        <section class="features">
            <ul>
                <li>Online payments</li>
            </ul>
        </section>
        <button>Get Started</button>
        <blockquote>Great product for our business needs and beyond.</blockquote>
        </body></html>
        """
        entities, relationships = extractor.extract(html, "https://example.com")
        appears_with = [r for r in relationships if r.relationship_type == "appears_with"]
        assert len(appears_with) >= 1


class TestDeduplication:
    def test_deduplicates_entities(self, extractor):
        html = """
        <html><body>
        <button>Get Started</button>
        <a href="/start">Get Started</a>
        </body></html>
        """
        entities, _ = extractor.extract(html, "https://example.com")
        ctas = [e for e in entities if e.entity_type == "cta" and e.name == "Get Started"]
        assert len(ctas) == 1


class TestEdgeCases:
    def test_empty_html(self, extractor):
        entities, relationships = extractor.extract("", "https://example.com")
        # Should not crash, may return empty or minimal results
        assert isinstance(entities, list)
        assert isinstance(relationships, list)

    def test_no_body(self, extractor):
        html = "<html><head><title>Test</title></head></html>"
        entities, relationships = extractor.extract(
            html, "https://example.com", page_title="Test"
        )
        assert isinstance(entities, list)
        assert isinstance(relationships, list)

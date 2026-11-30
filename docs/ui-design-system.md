# Awrlod UI Design System

## Visual reference
The approved landing-page reference defines two monochrome themes with the same information architecture.

### Dark theme
- Near-black page background and charcoal surfaces.
- White primary text, silver-gray secondary text.
- Compact header and left-aligned hero.
- Wide URL/search bar and compact result/status feedback.
- Thin borders, restrained radii, no decorative color gradients.

### Light theme
- White page and surfaces, black primary text, neutral gray secondary text.
- Centered visual treatment with a wide URL/search bar.
- Same content hierarchy and interactions as dark theme.
- Black primary action buttons.
- No pink, red, purple, lime, or other decorative accent backgrounds.

### Shared rules
- IBM Plex Sans for dark theme; Instrument Sans for light theme.
- Official Simple Icons brand glyphs for YouTube, TikTok, Instagram, Facebook, and X. Brand glyph colors are retained for recognition; the UI itself remains monochrome.
- No fabricated video thumbnail, title, duration, resolution, or download action.
- Result metadata may only be rendered after a permitted integration returns real source data.
- Sections stay editorial and compact: short headings, concise paragraphs, thin separators, no oversized cards or dense walls of text.
- Responsive and keyboard accessible; respect reduced-motion preferences.

## Landing page information architecture
1. Header and theme switch.
2. Hero and URL checker.
3. Platform marks and concise benefit row.
4. Supported platform availability.
5. Three-step usage explanation.
6. Formats and quality explanation.
7. Privacy explanation.
8. FAQ.
9. Footer.

## SEO and answer engine readiness
- Descriptive title and meta description.
- Relevant topic keywords without keyword stuffing.
- Open Graph and Twitter metadata.
- Semantic heading hierarchy and crawlable explanatory copy.
- Visible FAQs with matching FAQPage JSON-LD.
- Avoid fake ratings, unsupported performance claims, and false availability claims.
- Add canonical URLs and sitemap/robots configuration only after the production domain is confirmed.

## Product truth
Current backend recognizes and validates URLs only. It does not retrieve media metadata or download files. All five platform download integrations remain disabled until a permitted access path is verified and implemented.

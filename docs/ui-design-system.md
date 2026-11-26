# Awrlod UI Design System

**Version:** 1.0  
**Status:** Implementation baseline

## 1. Approved visual directions

Awrlod has two intentional visual modes. They share information architecture and interaction behavior, but not the same visual treatment.

### Dark Technical (default)
- Near-black page and surface colors.
- White primary text and silver secondary text.
- Compact, precise controls and restrained borders.
- Left-aligned hero with a two-column desktop layout.
- IBM Plex Sans for interface and display typography.
- No decorative gradients, glow, fake media, or ornamental backgrounds.

### Raycast-inspired Light
- Neutral, cool light page and white surfaces.
- Strong black typography and comfortable spacing.
- Centered hero and a focused search surface.
- Instrument Sans for interface and display typography.
- Restrained shadow only where it clarifies elevation.
- No pastel gradient wallpaper or ornamental illustrations.

The font shortlist is IBM Plex Sans, Instrument Sans, and Söhne. The current implementation uses IBM Plex Sans and Instrument Sans. Inter and Geist are excluded.

## 2. Design principles
- Use semantic grouping instead of wrapping every section in a card.
- Use borders for structure, not decoration.
- Avoid generic purple/blue palettes, random gradients, excessive radii, and decorative iconography.
- Do not fabricate video thumbnails, titles, durations, formats, or download states.
- Use the official Simple Icons brand paths for YouTube, TikTok, Instagram, Facebook, and X.
- Platform marks may use their recognizable brand colors; the rest of the interface remains neutral.
- Keep the same content and interaction model across both themes.
- Respect reduced-motion preferences.

## 3. Typography and spacing
- Dark Technical: IBM Plex Sans.
- Raycast-inspired Light: Instrument Sans.
- Small metadata uses restrained 9–11px sizing with clear contrast.
- Body copy uses readable 11–15px sizing depending on context.
- Layout spacing follows a 4px base rhythm.
- Content width is capped at 1180px.
- Mobile layout uses an 18px outer gutter.

## 4. Component states

### URL form
- Default: neutral border and visible URL placeholder.
- Focus: visible focus outline plus subtle focus border.
- Invalid: semantic danger border and text.
- Checking: disabled submit action and a progress indicator.
- Unavailable: recognized platform, explicit not-enabled state, and explanatory text.
- Error: readable error message with retry path.

### Platform item
- Always show the five target platforms.
- Use official brand glyphs and accessible names.
- Show integration availability separately from brand identity.
- Do not imply that a recognized platform is currently downloadable.

## 5. Motion
- Use motion only to communicate state or interaction.
- Typical transitions: 160–220ms.
- Prefer transform and opacity.
- Use ease-out for entry and ease-in for exit.
- Keep interactions interruptible.
- Disable nonessential motion for reduced-motion preferences.

## 6. Accessibility and quality gates
- Target WCAG 2.2 AA.
- All controls must be keyboard reachable and have visible focus.
- Use semantic landmarks, labels, and live status announcements.
- Do not rely on color alone to communicate availability or errors.
- Check contrast in both themes.
- Verify 320px mobile width, tablet, and desktop layouts.
- Verify loading, invalid, unavailable, and API error states in both themes.

## 7. Product truth
The UI must reflect implemented capabilities. The current API recognizes URLs but does not fetch metadata or media. All five download integrations remain unavailable. Do not display fabricated media previews or claim that downloads are available until a permitted integration is implemented and verified.

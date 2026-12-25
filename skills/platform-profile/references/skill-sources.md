# Sources of platform-profile

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Apple Human Interface Guidelines, Game controls (44x44 pt, 28x28 pt, thumb placement, floating stick): https://developer.apple.com/design/human-interface-guidelines/game-controls
- Apple Human Interface Guidelines, Accessibility, control size (iOS default 44x44 pt, minimum 28x28 pt): https://developer.apple.com/design/human-interface-guidelines/accessibility
- Playwright device list, `viewport` (the page) against `screen` in CSS pixels: iPhone 14 390x664 of 390x844, iPhone 15 393x659 of 393x852, Pixel 5 393x727 of 393x851, iPhone 14 landscape 340 high of 390; Galaxy S24 and Moto G4 are 360 wide: https://github.com/microsoft/playwright/blob/main/packages/playwright-core/src/server/deviceDescriptorsSource.json
- Android accessibility help, touch target size (48x48 dp, 8 dp apart): https://support.google.com/accessibility/android/answer/7101858
- Xbox Accessibility Guideline 101, text display (PC 18 px at 1080p; mobile 18 px at 100 dpi): https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/101
- Steam Hardware and Software Survey, primary display resolution: https://store.steampowered.com/hwsurvey
- Last verified: 2026-12.

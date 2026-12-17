# Text card

Use this layout when the AI tool has no built-in choice prompt. Keep the bold question line, the
numbered options and the closing line exactly; translate the words into the person's language.

```text
**Decision: Which look should the game have?**

1. Pixel art (recommended): small hand-placed pixels, like *Celeste*. Cheapest to make alone and
   fits your retro references.
2. Hand-drawn: painted sprites, like *Hollow Knight*. Beautiful but each animation takes days.
3. Low-poly 3D: simple 3D shapes, like *A Short Hike*. Easier to animate, needs Blender.
4. Other: describe what you want in your own words.

Reply with a number, or write what you want.
```

Rules the checker enforces:

- One line starting with `**Decision:` and ending with `?**`.
- Two to four numbered options before the free option, exactly one containing `(recommended)`,
  and the recommended one listed first.
- The last numbered option starts with `Other:` or a translation the checker knows (`Otra cosa:`,
  `Autre:`, `Andere:`, `Altro:`, `Outro:`, `Другое:`, `其他:`, `その他:`, `기타:`; see `FREE_LABELS`
  in `scripts/check_card.py`) and invites the person's own words.

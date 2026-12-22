# Sources of rollback-netcode

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- GGPO SDK, "GGPO Developer Guide" (input delay, prediction, save/load/advance callbacks):
  https://github.com/pond3r/ggpo
- GGRS, Rust rollback library (default max prediction 8): https://github.com/gschup/ggrs
- Tony Cannon, interview "Fight the lag!", Game Developer Magazine, September 2012.
- Infil, "Netcode explained" (rollback vs delay-based): https://words.infil.net/w02-netcode.html
- Last verified: 2026-12-19. `rollback_budget.py` is tested on fixtures.

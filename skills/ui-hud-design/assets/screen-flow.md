# Screen flow

Copy to `docs/screen-flow.md`. Each screen is pushed on a stack; Back pops it.

## Screens

| Screen | Opened from (push) | Default focus | Back goes to | Pauses game? | Notes |
|---|---|---|---|---|---|
| title | launch | Continue (or Play) | quit confirm | n/a | start in ≤ 2 presses |
| pause | gameplay (Start/Esc) | Resume | gameplay | yes | |
| settings | title, pause | first tab | previous screen | yes | changes saved on change |
| confirm | any destructive action | Cancel | previous screen | inherits | focus trapped |

## Flow

```text
launch → title → gameplay
                 gameplay ⇄ pause → settings → (confirm)
```

## Checks

- [ ] Every screen has a default focus and a Back target.
- [ ] Destructive actions open a confirm with Cancel focused.
- [ ] The game can be started in two presses or fewer.
- [ ] Settings are reachable from the title and from pause.

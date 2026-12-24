# Running sessions

Contents: research questions; recruiting; the session script; think-aloud; what to observe;
questions after play; surveys; metrics; severity scale; remote sessions.

## Research questions

Each round answers one or two questions tied to a design goal, written before recruiting:

- "Do new players find <the thing they need> without help?" (level guidance)
- "Do players describe <this part> with a word of the target aesthetic?"
- "Can players finish the first 15 minutes without opening the controls menu?" (onboarding)

A question decides the tasks, what to record and who to recruit.

## Recruiting

- Match the audience (genre experience, platform) and, for onboarding, people who have never seen
  the game.
- Five per round; new people each round.
- Include people with impairments when testing accessibility (intermediate tier and above).
- Get consent to record; keep recordings private to the team; store participant numbers, never names,
  in the issue log.

## The session script

1. Welcome: "We're testing the game, not you. There are no wrong answers. Please say what you're
   thinking as you play, even small things."
2. Practice think-aloud for 30 seconds on something unrelated (a menu, a picture).
3. Give the task in one sentence without game terms: "Find a way to reach <the place in sight>."
4. Observe in silence. If asked "what do I do?", answer "What would you try?".
5. Intervene only for crashes or after several minutes truly stuck; log the time.
6. Stop at the planned time, then questions.

## Think-aloud

Participants say what they see, think and try. If they go silent, prompt neutrally: "What are you
thinking?" Never: "Did you see <the thing they missed>?" (a leading question). Think-aloud slows players slightly;
do not use it when measuring times.

## What to observe

Timestamp each:

- Hesitations (stops moving, looks around, opens menus).
- Repeated failures at the same place and how they explain them.
- Misreadings (goes for decoration, misses an interactive object).
- Quotes, especially emotional ones ("oh no", "yes!").
- Body language: leaning in, sighing, checking the phone.
- Where they look, if eye tracking or face video is available.

## Questions after play

Open, about moments, not opinions of the whole:

- "Tell me about the moment at <the place you noted>. What were you trying to do?"
- "What was the most frustrating moment? The best one?"
- "How would you describe this game to a friend?" (compare with the target aesthetics)
- "Was there anything you wanted to do but couldn't?"

## Surveys

Short, after the interview, a 1–5 or 1–7 scale on statements tied to the target aesthetics
("I felt <aesthetic> during <this part>"), plus "Would you keep playing?" Numbers from five people show
direction, not significance.

## Metrics

From telemetry or by hand: time per task, deaths per encounter, attempts per jump, quits, menu
opens, time to first success. Compare between rounds on the same tasks.

## Severity scale

| Severity | Meaning |
|---|---|
| 4 Blocker | cannot progress without help; crash; soft-lock |
| 3 Major | long frustration, wrong mental model, would quit, unfair death |
| 2 Moderate | slowed down, recovered alone |
| 1 Minor | cosmetic, noticed only |

## Remote sessions

Video call with screen sharing and camera on, the build sent in advance, the same script. Ask the
participant to record locally if the connection is poor. Unmoderated remote tests (recorded alone)
work for simple tasks; moderated is better for think-aloud.

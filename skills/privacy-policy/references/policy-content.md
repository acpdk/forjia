# Policy content

Write in the player's language, for a player: short sentences, "the game" and "you". Say what
happens, not what "may" happen. Every fact comes from `privacy.json`; a fact that is not there is
asked, not guessed. Keep the order below and leave out a section only when its row says so.

| Section | Says | Leave out when |
|---|---|---|
| Title | "Privacy policy" in that language, and the game's name as in the store | never |
| Date | the day this text starts to apply | never |
| In short | two or three sentences: what the game collects, or that it collects nothing | never |
| Who is responsible | the developer's public name and the contact | never |
| What the game collects | per kind of data: what, where it comes from, what for, and the legal basis when players in the EU can play | never: with nothing collected, say it, and that saves and settings stay on the device |
| Who receives it | each company by name, with a link to its own policy, that it must protect the data as this policy says, and whether data leaves the player's country | nothing is shared |
| How it is protected | what is really done: encrypted on the way, who can open it | nothing is collected |
| How long, and how to delete it | the time per kind of data, how to ask, how to withdraw consent, and the account-deletion route if there are accounts | nothing is collected; then say what uninstalling removes |
| Your rights | see, correct, delete, limit, object, take a copy, and complain to the data protection authority | nothing is collected |
| Children | for whom the game is, and what happens if a child's data arrives by mistake | never |
| Changes | that the page shows the new date, and how players learn of an important change | never |

## When the game collects nothing

The policy is still a page with the title, date, name, contact, "in short", what stays on the
device, children and changes. Say what the store itself does: the store that delivers the game has
its own policy and may give the developer totals such as installs or crashes.

Check the claim first. "Nothing" is false when the game has any ad, analytics, crash, account,
leaderboard or cloud-save service, or sends anything to a server.

## The legal basis (players in the EU)

Name one per purpose. Common ones: the player agreed (consent); the feature the player asked for
needs it (contract); the developer's legitimate interest, which must be named. Which one applies
is a legal question: propose, say that it is a proposal, and let the person confirm it.

## The check

`check_privacy.py check` compares the first-language policy with `privacy.json` literally: the game,
the developer, the contact, the date, and each `data` and `shared_with` must appear with the same
words. So write `privacy.json` with the words of that policy. A translation is checked for the
names, the contact, the blanks and the same number of sections.

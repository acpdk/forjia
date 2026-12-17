# Platform certification

Consoles (PlayStation, Xbox, Nintendo Switch) and some storefronts require the game to pass the
platform holder's certification before release. Their requirement lists are confidential and
change; Forjia does not reproduce or invent them.

## Process

1. **Access.** The person (or their company) applies to each platform holder's developer
   program: PlayStation Partners, ID@Xbox / Xbox developer programs, Nintendo Developer Portal.
   Approval, devkits and agreements are theirs to obtain; plan months, not days.
2. **Engine support.** Console export comes from the engine vendor's platform modules under the
   same programs (Unity and Unreal), or from third-party porting partners (Godot). Confirm before
   committing to a console target (`gamedev-start` engine matrix).
3. **Requirements as guarantees.** When the documents arrive, copy each requirement's ID and short
   title (no confidential text in public repositories) into the game sheet's guarantees, each
   with a test or a manual check. Keep confidential material in private storage as the
   agreements require.
4. **Test plan.** Run the platform holder's own test cases on devkits; record results per build.
5. **Submission.** Book slots early; plan buffer for at least one resubmission; freeze content
   for the release candidate.
6. **Patches** go through certification too; plan them like small releases.

## Handheld PC and storefront programs

Programs such as Steam Deck compatibility review are run by the store; follow `steam-publish`
and the store's current documentation for what is tested.

## What the agent does

- Builds, runs automated checks and keeps the evidence for each requirement.
- Never claims a requirement is met without the artifact, and never fills in a requirement
  from memory: if the document is not available in the session, the item stays open.

# Before and after

Contents: exposition · stated feelings · same voice · wall of text · barks · choices · callbacks

Each pair shows a default a model writes and the rewrite. The rewrite is what the narrative
review scores at 3 or 4.

## Exposition

Before:

> KING: As you know, my son, our kingdom has been at war with the Northmen for ten years, ever
> since your mother died in the raid on the eastern villages.

After (the fact is in the world; the line carries a want):

> *(Ten years of torn northern banners hang above the throne.)*
> KING: Your mother hated this hall. Too cold. Stay for supper.

## Stated feelings

Before:

> MIRA: I am so angry that you left me behind at the docks.

After (deflection and action):

> MIRA: *(keeps gutting the fish)* Docks were quiet. Nobody needed rescuing.

## Same voice

Before (three speakers, one register):

> GUARD: We must proceed to the gate with caution.
> SMUGGLER: We must be cautious at the gate.
> PRIEST: Caution is required at the gate.

After (vocabulary, rhythm and what they avoid differ):

> GUARD: Gate. Slow. Eyes up.
> SMUGGLER: Gate's watched Tuesdays. Today's Tuesday. Funny old world.
> PRIEST: Let us hope the gatekeeper is a merciful man, for once.

## Wall of text

Before (one speaker, five lines, the player waiting):

> SAGE: Long ago the lanterns kept the fog away. / Then the keepers grew old. / Then the order
> fell. / The fog returned. / Now only you remain.

After (two lines, the rest found in the world and in play):

> SAGE: The lanterns kept the fog out. Once.
> SAGE: Light one. You'll see why it stopped.

## Barks

Before (one line, every time):

> GUARD (spotted): Intruder!

After (variants, intensity, information, context):

> bark.guard.spotted.01 — There! By the crates!
> bark.guard.spotted.02 — Movement, west side!
> bark.guard.spotted.03 — Light's moving. Get over here!
> bark.guard.hurt_low.01 — I can't hold the gate alone! *(tells the player he is breaking)*

## Choices

Before (hidden tone, lopsided length):

> 1. Ask about the ferry.
> 2. Tell him you have travelled very far and you need answers about what happened right now.

After (tone visible, parallel length):

> 1. [Calm] "What happened to the ferry?"
> 2. [Push] "Tell me what you saw."

## Callbacks

Choice in act 1: the player gives the harbour master their last coin (`sets gave_coin`).
Callback in act 3, a bark when the player passes the docks:

> bark.harbour_master.callback.01 *(requires gave_coin)* — Still owe you that coin. Don't think
> I forgot.

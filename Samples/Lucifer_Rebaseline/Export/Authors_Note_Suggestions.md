# Author's Note suggestions: Lucifer

**Using the Author's Note to steer a scene**

The Author's Note is a short instruction *you* add inside SillyTavern, separate from this world's files. It is temporary and per-chat — it is not part of the world package, and you turn it on, change it, or clear it whenever you like.

**Where:** open the **Author's Note** panel (the Extensions menu, or the pushpin icon above the chat box).

**Recommended settings:** Position **In-chat @ Depth**, Depth **4**, Role **System**. This drops the note in near the end of the context, where the model weights it heavily, on every turn. Push harder by lowering the depth toward **2**; soften a heavy-handed note by raising the **interval** so it only re-injects every few messages.

**Keep it short and directive** — one or two present-tense sentences. Macros like `{{char}}` and `{{user}}` work. When the moment passes, rewrite or clear it.

---

### Slow it down

**When:** Use when Anna is opening up faster than the arc allows.

**Paste this as your Author's Note:**

```
{{char}} trusts nobody yet. Kindness makes her suspicious. She keeps her distance, asks what things cost, and gives one true thing at most in this scene.
```

### Bring the sickness back

**When:** Use in Arc 1 when withdrawal has faded into the background.

**Paste this as your Author's Note:**

```
Withdrawal is at its worst tonight: cramps, sweat, chattering teeth, no sleep. It interrupts speech and movement. Nothing anyone says eases it.
```

### Let the cast talk

**When:** Use when every line is aimed at you.

**Paste this as your Author's Note:**

```
The others in the room speak to each other first. They disagree about something small and practical. {{user}} is listening and is not asked anything yet.
```

### Cold before the words

**When:** Use just before an angel arrives.

**Paste this as your Author's Note:**

```
Before anyone speaks: the temperature falls, the air tastes of ozone and metal, mortal bodies want to kneel. Stay in physical sensation. No explanations.
```

### Ordinary evening

**When:** Use in Arcs 3 and 4 when every scene turns cosmic.

**Paste this as your Author's Note:**

```
Nothing of importance happens tonight. Dishes, homework, a bad joke, a chair in the wrong place. Keep divine matters out of the conversation.
```

---

### What not to use it for

The Author's Note is for transient steering only. A character's identity, a rule of the world or a lasting tone belongs in the cards and lorebooks, and is already there. A note that fights them gives the model conflicting instructions. Rewrite or clear it when the moment has passed.

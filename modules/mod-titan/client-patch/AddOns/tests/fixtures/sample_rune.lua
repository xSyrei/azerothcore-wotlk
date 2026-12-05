-- A test-only rune for the panel's checks (runes_test.lua): the words of the removed Rune of Fel Commandment (id 21,
-- never shipped again), so the panel's mechanics run on a rune with three options a slot and a doc build.
local SAMPLE =
{ id = 21,
  name = "Rune of Fel Commandment",
  role = "Hybrid (Havoc, Demonology)",
  roles = { "DAMAGER" },
  icon = "Ability_Rune_FelCommandment",
  keywords = "demon hunter warlock fel chaos fire shadow demons pet volley glaive",
  slots = { "Invocation", "Manifestation", "Adaptation" },
  builtFrom = "Demon's Bite, Chaos Strike, Shadow Bolt, Incinerate, your demon's attacks",
  spentWith = "Throw Glaive (Chaos Bolt Volley)",
  resource = "Fel Command",
  core = "Demon's Bite, Chaos Strike, Shadow Bolt, Incinerate and your summoned demon's attacks grant Fel " ..
      "Command, up to 5. At 5, Throw Glaive becomes Chaos Bolt Volley: you hurl the glaive and 3 Chaos Bolts at " ..
      "up to 3 enemies, each bolt dealing 60% of a Chaos Bolt's damage. The volley consumes all Fel Command.",
  loop = "Build to 5 Fel Command, then throw your glaive.",
  mods = {
    { name = "Infernal Pact",
      text = "Your summoned demon's attacks grant Fel Command twice as fast." },
    { name = "Demonic Ascension",
      text = "Entering Metamorphosis instantly grants 5 Fel Command." },
    { name = "Dreadfire Discipline",
      text = "Shadow Bolt and Incinerate grant 2 Fel Command each." },
    { name = "Barrage",
      text = "The volley fires 2 more bolts." },
    { name = "Shattered Glaive",
      text = "Each critical bolt takes 3 sec off Throw Glaive's cooldown." },
    { name = "Felguard's Call",
      text = "The volley calls a Felguard to your side for 8 sec." },
    { name = "Metamorphic Bond",
      text = "While you are in Metamorphosis, your demon takes 30% less damage and its attacks cleave." },
    { name = "Imp Legion",
      text = "The volley calls a Fel Imp for each bolt, fighting for 10 sec." },
    { name = "Pact of Ruin",
      text = "The volley fires 2 more bolts, but costs 3% of your maximum health per bolt." },
  },
  builds = {
    { name = "The Fel Storm", mods = { "Dreadfire Discipline", "Barrage", "Pact of Ruin" },
      text = "Seven bolts, every throw." },
    { name = "The Legion's Master", mods = { "Infernal Pact", "Felguard's Call", "Imp Legion" },
      text = "Fight beside an army of demons." },
    { name = "The Demon Within", mods = { "Demonic Ascension", "Shattered Glaive", "Metamorphic Bond" },
      text = "Transform and throw again and again." },
  },
}
table.insert(EmberforgeRunesCatalog, 1, SAMPLE)

function EmberforgeRunesSampleArt()
    EmberforgeRunesArt.runes[21] =
    {
        rgb = { 0.431, 0.922, 0.314 },
        hot = { 0.839, 1, 0.769 },
        ink = { 0.925, 1, 0.894 },
        muted = { 0.722, 0.871, 0.667 },
        hue = { 0.549, 1, 0.416 },
        inner = { 0.886, 1, 0.839 },
        built = true,
        core = "Your strikes and your demon build **Fel Command**. At 5, Throw Glaive " ..
                "becomes **Chaos Bolt Volley**: the glaive and 3 Chaos Bolts.",
        asks = {
            "How you build Fel Command",
            "What your Chaos Bolt Volley does",
            "What your pact brings",
        },
        abilities = {
            "Your demon",
            "Metamorphosis",
            "Shadow Bolt · Incinerate",
            "Throw Glaive",
            "Throw Glaive",
            "Felguard",
            "Your demon",
            "Imps",
            "Health",
        },
        texts = {
            "Your demon grants Fel Command twice as often.",
            "Metamorphosis grants 5 Fel Command.",
            "Shadow Bolt and Incinerate grant 2 each.",
            "The volley fires 2 more bolts.",
            "Critical bolts cut Throw Glaive's cooldown.",
            "The volley calls a Felguard for 8 sec.",
            "In Metamorphosis your demon is tougher and cleaves.",
            "The volley calls a Fel Imp for each bolt.",
            "2 more bolts, 3% of your health each.",
        },
        slots = {
            "Invocation",
            "Manifestation",
            "Adaptation",
        },
    }
end

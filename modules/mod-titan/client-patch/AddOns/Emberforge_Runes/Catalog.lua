-- The Legendary Runes the server builds (src/runes.cpp numbers them; each from its own design doc). The first draft's
-- twenty placeholder runes are gone. Modifiers: 3 per slot, in slot order; keywords: words the panel's search also
-- finds a rune by. retired: taken out while its design is reworked (src/runes.cpp, RETIRED_RUNES): not listed.
EmberforgeRunesCatalog = {
    { id = 21,
      name = "Rune of Fel Commandment",
      retired = true,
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
    },
    { id = 22,
      name = "Rune of the Sanctified Paragon",
      role = "Any (Consecration)",
      roles = { "DAMAGER", "HEALER", "TANK" },
      icon = "Ability_Rune_SanctifiedParagon",
      keywords = "paladin holy consecration ground light aura judgment holy shock shield of righteousness charge " ..
          "divine shield flash heal",
      slots = { "Presence", "Manifestation", "Covenant" },
      builtFrom = "Consecration",
      spentWith = "Consecration (on and off)",
      resource = "Mana (1% of base a second)",
      core = "Consecration becomes a toggleable aura that follows you within 8 yards, dealing Holy damage to each " ..
          "enemy in it every second at 100% of your normal Consecration tick, and 5% more for each other enemy in " ..
          "it (20% more with 4). Its healing and protection Manifestations pulse at 40% of a tick. While active, it " ..
          "consumes 1% of your base mana each second and ends if you cannot pay it. It replaces your normal " ..
          "Consecration. Judgment on an enemy in the aura adds half a tick of Holy damage, once every 6 sec. " ..
          "Crusader Strike on an enemy in the aura makes the aura's next tick on it deal double. Holy Shock healing " ..
          "an injured ally in it heals " ..
          "another injured ally within 8 yards for 15% as much, once every 8 sec. Shield of Righteousness on an " ..
          "enemy in it shields you for 3% of your maximum health for 4 sec, once every 8 sec.",
      loop = "Choose what your sanctuary does: damage through the pack, healing or protection.",
      mods = {
        {
          name = "Boundless Sanctity",
          text = "The aura reaches 12 yards instead of 8, and each other enemy in it adds 8% instead of 5%.",
        },
        {
          name = "Hallowed Footsteps",
          text = "The aura shrinks to 4 yards, but moving leaves sanctified footsteps for 2 sec that tick " ..
              "like the aura. An enemy is hit once a tick, however many it stands in.",
        },
        {
          name = "Seat of the Paragon",
          text = "Standing still for 3 sec raises the aura's damage, healing and shields by 10% until you " ..
              "move.",
        },
        { name = "Consecrated Charge",
          text = "After Charge, the aura reaches 4 yards farther for 4 sec and its next tick is 15% stronger, once " ..
              "every 12 sec." },
        { name = "Sanctuary March",
          text = "Divine Shield while the aura is on makes its next 3 seconds cost no mana, once every 60 sec." },
        {
          name = "Sanctified Condemnation",
          text = "Damage: each tick on an enemy raises its damage taken from your aura by 3%, up to 15%. " ..
              "Lost 2 sec after it leaves the aura.",
        },
        {
          name = "Merciful Ground",
          text = "Healing: the aura no longer deals damage. Each second it heals every injured party member in " ..
              "range for a support pulse.",
        },
        {
          name = "Shelter of the Paragon",
          text = "Protection: the aura no longer deals damage. Every 5 sec it shields a nearby party " ..
              "member for 5 support pulses. One shield at a time.",
        },
        { name = "Radiant Judgment",
          text = "Damage: Judgment's bonus in the aura is a whole tick instead of half. The aura keeps dealing " ..
              "damage." },
        { name = "Healing Light",
          text = "Healing: the aura no longer deals damage; each second it heals every injured party member in " ..
              "range for 75% of a support pulse, and your Flash Heal on the most injured of them heals 30% more, " ..
              "once every 8 sec." },
        {
          name = "Bastion of Faith",
          text = "The aura's damage generates 50% more threat. Needs a damaging Manifestation (Sanctified " ..
              "Condemnation or Radiant Judgment).",
        },
        {
          name = "Weight of the Unworthy",
          text = "An enemy hit by 3 ticks in a row has its movement speed reduced by 15% while it stays in " ..
              "the aura. Needs a damaging Manifestation (Sanctified Condemnation or Radiant Judgment).",
        },
        {
          name = "Measured Devotion",
          text = "The aura costs 0.75% of your base mana a second instead of 1%.",
        },
        { name = "Dawnward",
          text = "Holy Shock's second heal also shields its ally for 20% of that heal for 4 sec, once every 8 sec." },
        { name = "Paragon's Aegis",
          text = "Shield of Righteousness's shield in the aura is 4% of your maximum health instead of 3%." },
      },
      builds = {
        {
          name = "The Living Sanctuary",
          mods = { "Boundless Sanctity", "Merciful Ground", "Measured Devotion" },
          text = "Wider single-target healing with reduced output and lower upkeep.",
        },
        {
          name = "The Immovable Paragon",
          mods = { "Seat of the Paragon", "Sanctified Condemnation", "Bastion of Faith" },
          text = "Stationary damage and increased threat; no passive mitigation.",
        },
        {
          name = "The Hallowed March",
          mods = { "Hallowed Footsteps", "Sanctified Condemnation", "Weight of the Unworthy" },
          text = "Narrower coverage, short trails, and a delayed slow.",
        },
      },
    },
    { id = 23,
      name = "Rune of the Stormbound Conduit",
      role = "DPS (Lightning Bolt, Earth Shock)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_StormboundConduit",
      keywords = "shaman lightning nature electric elemental enhancement lightning bolt chain lightning earth shock " ..
          "lightning shield maelstrom weapon fulmination charges caster hybrid ball lightning storm lance",
      slots = { "Bolt", "Shield", "Release" },
      builtFrom = "Lightning Bolt, Chain Lightning",
      spentWith = "Earth Shock",
      resource = "Lightning Shield charges, up to 9",
      core = "Charging: Lightning Bolt adds a charge to your Lightning Shield, 2 when cast instantly; Chain " ..
          "Lightning adds 2. The shield holds up to 9. Fulmination: Earth Shock releases every charge above 3 at " ..
          "its target, each 25% of your power (the higher of your spell power and attack power) as Nature damage, " ..
          "and the strike is 8% stronger for each charge released (6 charges: 6 x 25% x 1.48 = 222% of your " ..
          "power). Full Charge: at 9 charges your next Earth Shock is free and its Fulmination deals 50% more. " ..
          "Conduit: Lightning Bolt arcs 20% of its damage to another enemy within 10 yards. Lightning Shield: the " ..
          "charges live on it (3 of its own); no shield, no charging. Maelstrom Weapon: a Lightning Bolt cast " ..
          "instantly by it adds 2 charges.",
      loop = "Bolt (or Maelstrom Weapon instant bolts) to fill the shield, Earth Shock to release it.",
      mods = {
        { name = "Ball Lightning",
          text = "Lightning Bolt becomes Ball Lightning: a slow orb that zaps the nearest enemy within 8 yards for " ..
              "10% of your power every 0.5 sec on its way, then bursts for 38% of your power on its target and " ..
              "half that on every other enemy within 8 yards. It adds 2 charges." },
        { name = "Overload",
          text = "Lightning Bolt has a 25% chance to strike its target again for half its damage, adding a charge." },
        { name = "Forked Conduit",
          text = "Lightning Bolt deals 20% more, and its arc strikes 2 enemies for 40% each." },
        { name = "Supercharge",
          text = "Chain Lightning adds 1 more charge for each enemy it hits." },
        { name = "Maelstrom Conduit",
          text = "Lightning Bolt adds 2 charges (4 cast instantly); each stack of Maelstrom Weapon it spends adds " ..
              "one more." },
        { name = "Static Field",
          text = "At 6 charges or more, your Lightning Shield zaps an enemy within 10 yards every 2 sec in combat " ..
              "for 30% of your power, spending nothing." },
        { name = "Reflux",
          text = "A charge gained while your shield is full is released at once at your target, for 40% of your " ..
              "power." },
        { name = "Lightning Rod",
          text = "Earth Shock (or Storm Lance) leaves a Lightning Rod on its target for 6 sec: your Lightning " ..
              "Bolts at it add 1 more charge." },
        { name = "Galvanize",
          text = "Each charge above 3 gives you 3% more Nature damage." },
        { name = "Storm Battery",
          text = "In combat, your shield gains a charge every 3 sec." },
        { name = "Storm Lance",
          text = "Earth Shock becomes Storm Lance: a lance 30 yards long that strikes its target for 20% of your " ..
              "power plus 10% for each charge you hold, and up to 4 others in its line for a quarter of that. It " ..
              "spends no charges." },
        { name = "Chain Fulmination",
          text = "Fulmination deals 20% more, and arcs to 2 more enemies within 10 yards for 30% of it." },
        { name = "Aftershock",
          text = "Fulmination leaves 40% of its damage again as Nature damage over 6 sec on its target." },
        { name = "Overflow",
          text = "Your Lightning Shield holds up to 12 charges, and Full Charge's Fulmination deals 75% more " ..
              "instead of 50%." },
        { name = "Static Surge",
          text = "Releasing 5 charges or more makes your next Lightning Bolt instant (2 charges)." },
      },
      builds = {
        { name = "The Storm Caller", mods = { "Ball Lightning", "Static Field", "Storm Lance" },
          text = "Lightning everywhere at once." },
        { name = "The Battery", mods = { "Overload", "Galvanize", "Static Surge" },
          text = "Charge, release, charge again." },
        { name = "The Stormblade", mods = { "Maelstrom Conduit", "Storm Battery", "Chain Fulmination" },
          text = "A hybrid, charged by the storm." },
      },
    },
    { id = 24,
      name = "Rune of Echoing Thunder",
      role = "Tank (Revenge, Thunder Clap)",
      roles = { "TANK" },
      icon = "Ability_Rune_EchoingThunder",
      keywords = "warrior protection thunder nature shield avoidance dodge parry block revenge thunder clap ward " ..
          "thunderfield lightning shield consecration flame shock icy touch frost fever earth shield",
      slots = { "Charge", "Release", "Resonance" },
      builtFrom = "Attacks you dodge, parry or block",
      spentWith = "Revenge, Thunder Clap",
      resource = "Thunder, up to 20% of your health",
      core = "Each attack you dodge or parry charges Thunder with 27% of the blow; each attack you block, with 13% " ..
          "of the blow. Attacks from enemies other than your target charge 40% as much. Thunder holds up to 20% of " ..
          "your maximum health (30% while you stand in your Thunderfield). Stormstep: while Thunder holds any " ..
          "charge, you dodge and parry your target's attacks 3% more often each. Revenge releases all your Thunder " ..
          "as Thunder Ward, an absorb of that much for 10 sec, added to what is left of the last one, and strikes " ..
          "its target for 50% of your attack power plus 50% of the Thunder released as Nature damage. Thunder Clap " ..
          "releases it the same way, its Thunder Strike hitting every enemy it hits (up to 5) for 25% of your " ..
          "attack power plus 25% of the Thunder released, and lays a Thunderfield where you stand for 16 sec.",
      loop = "Dodge, parry and block to charge Thunder; Revenge and Thunder Clap to turn it into a ward.",
      mods = {
        { name = "Storm Reflexes",
          text = "Stormstep is 5% more dodge and parry each instead of 3%." },
        { name = "Bulwark Thunder",
          text = "A blocked attack charges 22% of the blow instead of 13%." },
        { name = "Rolling Front",
          text = "Thunder Clap charges Thunder with 2% of your maximum health before it releases." },
        { name = "Stormheart",
          text = "Each Lightning Shield orb an enemy's hit takes charges Thunder with 1% of your maximum health, " ..
              "once every 3 sec." },
        { name = "Consecrated Storm",
          text = "Standing in your Consecration, attacks you avoid or block charge 30% more." },
        { name = "Reverberating Impact",
          text = "Thunder Clap's Thunder Strike deals 50% of the Thunder released instead of 25%, and hits up to 8 " ..
              "enemies." },
        { name = "Focused Peal",
          text = "Revenge's Thunder Ward is 15% larger." },
        { name = "Deafening Peal",
          text = "Enemies a Thunder Strike hits attack 4% slower for 6 sec." },
        { name = "Flame Echo",
          text = "A Thunder Strike on your Flame Shock target burns it for 40% of the strike's damage over 6 sec." },
        { name = "Frost Echo",
          text = "A Thunder Strike on your Frost Fever target also deals 25% of your attack power as Frost damage " ..
              "and slows it by 25% for 3 sec." },
        { name = "Commanding Thunder",
          text = "Revenge's Thunder Strike causes twice the threat and deals 10% more, and its target deals you 3% " ..
              "less damage for 6 sec." },
        { name = "Sheltering Reverberation",
          text = "Thunder Ward absorbs 15% more." },
        { name = "Deafening Impact",
          text = "Enemies under your Thunder Clap deal you 4% less physical damage." },
        { name = "Revenge of the Storm",
          text = "Revenge's Thunder Ward is 35% larger, and Revenge gives 10 Rage, once every 8 sec." },
        { name = "Tidal Shield",
          text = "Your Earth Shield healing you charges Thunder with 8% of the heal, once every 6 sec." },
      },
      builds = {
        { name = "The Storm Wall", mods = { "Bulwark Thunder", "Reverberating Impact", "Sheltering Reverberation" },
          text = "Every block a ward, every Thunder Clap the pack's." },
        { name = "The Hammer", mods = { "Storm Reflexes", "Focused Peal", "Commanding Thunder" },
          text = "Slip the boss's blows; Revenge on the one that matters." },
        { name = "The Deafening Front", mods = { "Rolling Front", "Deafening Peal", "Deafening Impact" },
          text = "Thunder rolls across the whole pack." },
      },
    },
    { id = 25,
      name = "Rune of the Wellspring",
      role = "Healer (Chain Heal, Riptide)",
      roles = { "HEALER" },
      icon = "Ability_Rune_Wellspring",
      keywords = "shaman restoration water nature chain heal riptide renew holy shock soothing mist " ..
          "power word shield wellspring reservoir release",
      slots = { "Spring", "Current", "Undertow" },
      builtFrom = "Your heals on your Riptide's ally",
      spentWith = "Chain Heal on them",
      resource = "The Wellspring, up to 300% of your spell power",
      core = "Riptide places your Wellspring on its target: it stays on that ally for 20 sec, renewed by every " ..
          "Riptide you cast on them, and moves, with all it holds, to whoever you Riptide next. Every heal of " ..
          "yours on the bearer fills it with 60% of what it healed; it holds up to 300% of your spell power. Chain " ..
          "Heal on the bearer heals them 20% more, keeps your Riptide on them and releases the Wellspring: it " ..
          "flows to the most injured other ally within 12.5 yards, at most 150% of your spell power on each, then " ..
          "on to the next most injured, up to 3 allies (if no one else is near, onto the bearer). What is left " ..
          "stays in the Wellspring. The number on the Wellspring is how full it is, in percent. Riptide on the " ..
          "bearer makes the next release 20% stronger (8 sec). Out of combat the Wellspring runs dry.",
      loop = "Riptide on the tank, heal the tank, and let Chain Heal on them pour the Wellspring onto the group.",
      mods = {
        { name = "Flowing Waters",
          text = "Every 6 sec the Wellspring heals the most injured ally within 8 yards of its bearer for 20% of " ..
              "your healing power." },
        { name = "Lasting Spring",
          text = "The Wellspring holds 30% more (390% of your spell power)." },
        { name = "Widening Waters",
          text = "The release reaches 18 yards, and each ally it heals also heals for 10% of your healing power " ..
              "over 6 sec." },
        { name = "Riptide Spring",
          text = "Healing Wave on the bearer also heals another injured ally within 10 yards for 25% of your " ..
              "healing power, once every 8 sec." },
        { name = "Renewing Spring",
          text = "Your Renew on the bearer fills the Wellspring three times as much." },
        { name = "Deep Current",
          text = "The release heals 40% more on an ally below half health, 10% more otherwise." },
        { name = "Split Tributary",
          text = "The release heals 30% more, but no ally takes more than half of it." },
        { name = "Concentrated Current",
          text = "The first ally the release reaches is healed 30% more." },
        { name = "Overflow",
          text = "Healing the full Wellspring cannot hold heals the most injured other ally at once for 70% of it." },
        { name = "Guided Current",
          text = "Holy Shock healing the bearer makes the next release within 8 sec also heal one more ally for 25% " ..
              "as much." },
        { name = "Tidal Shelter",
          text = "The release also shields each ally it heals for 25% of it for 4 sec." },
        { name = "Long Reach",
          text = "The release reaches 20 yards and heals 20% more." },
        { name = "Renewing Current",
          text = "The release also heals each ally for 25% of it over 4 sec." },
        { name = "Jade Current",
          text = "Your Soothing Mist on the bearer fills the Wellspring. The first two Chain Heals you cast on your " ..
              "Soothing Mist's own target while channelling it are cast at once and keep the channel." },
        { name = "Shielded Spring",
          text = "If your Power Word: Shield is on the release's ally, it also shields them for 30% of the release " ..
              "for 4 sec." },
      },
      builds = {
        { name = "The Deep Well", mods = { "Lasting Spring", "Deep Current", "Tidal Shelter" },
          text = "A deep reservoir for the ones in danger." },
        { name = "The Wide River", mods = { "Widening Waters", "Split Tributary", "Renewing Current" },
          text = "Spread the release far and wide." },
        { name = "The Tidecaller", mods = { "Riptide Spring", "Overflow", "Long Reach" },
          text = "Riptide keeps the spring; what it cannot hold spills over." },
      },
    },
    { id = 26,
      name = "Rune of the Wandering Mist",
      role = "Healer (Soothing Mist)",
      roles = { "HEALER" },
      icon = "Ability_Rune_WanderingMist",
      keywords = "monk mistweaver mist nature heal soothing vivify enveloping renew riptide holy shock chain heal",
      slots = { "Mistflow", "Technique", "Approach" },
      builtFrom = "Your heals on your Soothing Mist target",
      spentWith = "Wandering Mist, Enveloping Mist and Vivify",
      resource = "None",
      core = "Every heal of yours on your Soothing Mist target while you channel it spills over: a Wandering Mist " ..
          "heals your most injured other ally within 20 yards of the target for 60% of that heal. That covers the " ..
          "mist's ticks, and Vivify, Enveloping Mist or anything else you weave into it. Enveloping Mist and Vivify " ..
          "on your Soothing Mist target are cast at once and keep the channel. Renew: a Wandering Mist on your " ..
          "Renew target heals 15% more.",
      loop = "Channel Soothing Mist on the one who needs it most and weave your heals into it; the mist finds the " ..
          "next.",
      mods = {
        { name = "Flowing Currents",
          text = "Wandering Mist reaches 30 yards, and each one jumps on to one more injured ally for 20% of it." },
        { name = "Drifting Mist",
          text = "Each Wandering Mist goes to 2 allies, healing 60% as much each." },
        { name = "Gathering Mists",
          text = "Wandering Mist heals allies below half health for 60% more." },
        { name = "Renewing Mist",
          text = "Wandering Mist on your Renew target makes it last 2 sec longer (up to 6 sec for each cast), once " ..
              "every 3 sec." },
        { name = "Tidal Mist",
          text = "Wandering Mist on your Riptide target also heals another injured ally within 8 yards for 150% of " ..
              "it, once every 6 sec." },
        { name = "Comforting Veil",
          text = "Enveloping Mist woven into the channel also wraps your most injured nearby ally in a Lesser " ..
              "Enveloping Mist that heals 30% as much." },
        { name = "Vivacious Flow",
          text = "Vivify woven into the channel heals 15% more." },
        { name = "Peaceful Focus",
          text = "Soothing Mist heals 60% more on a target with your Enveloping Mist." },
        { name = "Holy Thread",
          text = "Holy Shock on your Soothing Mist target is cast at once and keeps the channel, and its Wandering " ..
              "Mist heals twice as much." },
        { name = "Chain of Jade",
          text = "Chain Heal on your Soothing Mist target is cast at once and keeps the channel, once every 8 sec." },
        { name = "Lingering Mist",
          text = "Wandering Mist also heals its ally for 15% of it over 4 sec." },
        { name = "Rolling Mist",
          text = "Moving your Soothing Mist to another ally leaves 4 more ticks over 4 sec on the last one, once " ..
              "every 12 sec." },
        { name = "Jade Shelter",
          text = "Every Wandering Mist also shields its ally for 15% of its healing for 4 sec." },
        { name = "Renewing Breath",
          text = "Wandering Mist on your Renew target heals 60% more instead of 15%." },
        { name = "Earthen Cocoon",
          text = "Wandering Mist on an ally below half health also shields them for 60% of its healing for 4 sec." },
      },
      builds = {
        { name = "The Mistwalker", mods = { "Flowing Currents", "Vivacious Flow", "Rolling Mist" },
          text = "Heal everyone, leave nobody behind." },
        { name = "The Jade Wall", mods = { "Gathering Mists", "Peaceful Focus", "Jade Shelter" },
          text = "Keep the ones in danger standing." },
        { name = "The Gentle Rain", mods = { "Drifting Mist", "Comforting Veil", "Lingering Mist" },
          text = "Spread the mist thin and wide." },
      },
    },
    { id = 27,
      name = "Rune of the Threefold Grave",
      retired = true,
      role = "Melee DPS or Tank (Icy Touch, Plague Strike, Blood Strike)",
      roles = { "DAMAGER", "TANK" },
      icon = "Ability_Rune_ThreefoldGrave",
      keywords = "death knight blood frost shadow graves undead aoe",
      slots = { "Burial Grounds", "Gravekeeper", "Shared Burial" },
      builtFrom = "Icy Touch, Plague Strike, Blood Strike",
      spentWith = "Your Graves (automatic)",
      resource = "One Grave of each kind",
      core = "Icy Touch lays a Frozen Grave beneath its target (Frost damage and a 30% slow), Plague Strike a " ..
          "Plagued Grave (Shadow damage), Blood Strike a Crimson Grave (damage): one of each, 8 sec. Enemies in two " ..
          "or more take 20% more from your Graves. Every Blood Strike also shields you for 5% of your health, up to " ..
          "15%.",
      loop = "Strike with all three runes on the same enemy and stack your Graves under it.",
      mods = {
        { name = "Far-Reaching Graves",
          text = "Your Graves are 50% wider." },
        { name = "Long Rest",
          text = "Your Graves last 12 sec." },
        { name = "March of the Dead",
          text = "Your Graves follow the enemy they were laid beneath." },
        { name = "Cruel Winter",
          text = "The Frozen Grave slows by 50%, and enemies leaving it stay slowed for 3 sec." },
        { name = "Grave Pestilence",
          text = "The Plagued Grave infects the enemies it damages with a short disease." },
        { name = "Crimson Bastion",
          text = "Blood Strike's shield holds up to 25% of your health." },
        { name = "Deep Burial",
          text = "Enemies in two or more Graves take 35% more instead of 20%." },
        { name = "Grave Hunger",
          text = "Your Graves deal 25% more to enemies below 35% health." },
        { name = "Grave Ward",
          text = "Each second, your Graves heal you for 1% of your health per enemy in them (up to 3%)." },
      },
      builds = {
        { name = "The Necropolis", mods = { "Far-Reaching Graves", "Grave Pestilence", "Deep Burial" },
          text = "Bury the whole pack." },
        { name = "The Hunter of the Dead", mods = { "March of the Dead", "Cruel Winter", "Grave Hunger" },
          text = "Let nothing escape its grave." },
        { name = "The Undying", mods = { "Long Rest", "Crimson Bastion", "Grave Ward" },
          text = "Stand in your own graveyard and never fall." },
      },
    },
    { id = 28,
      name = "Rune of the Unbroken Onslaught",
      retired = true,
      role = "Melee DPS (Mortal Strike or Bloodthirst)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_UnbrokenOnslaught",
      keywords = "warrior arms fury bleed physical cleave wake",
      slots = { "Wake", "Follow-Through", "Pursuit" },
      builtFrom = "Mortal Strike or Bloodthirst",
      spentWith = "Any other melee ability",
      resource = "None: your Weapon Wake",
      core = "Mortal Strike or Bloodthirst cuts a Weapon Wake through its target for 6 sec. Your next " ..
          "other melee ability rips it open: every enemy in it (up to 6) takes 96% of a weapon swing as " ..
          "damage, and its first target takes 25% more damage.",
      loop = "Mortal Strike, then anything else: every strike lands twice.",
      mods = {
        { name = "Executioner's Cut",
          text = "A narrow cleft through your target: the wake's first target takes 50% more damage " ..
              "instead of 25% more." },
        { name = "Whirling Steel",
          text = "The wake is a crescent 8 yards wide in front of you, instead of a line through your " ..
              "target." },
        { name = "Raking Passage",
          text = "The wake reaches 14 yards past your target, hitting the enemies behind it." },
        { name = "Overpowering Echo",
          text = "The wake rips open twice: once for each of your next two melee abilities, 96% of a " ..
              "weapon swing each time." },
        { name = "Bloodletting",
          text = "Enemies the wake hits bleed for 30% of the wake's damage every second for 4 sec (120% of " ..
              "its damage in all)." },
        { name = "Aftershock",
          text = "1.5 sec after the wake rips open, it strikes again for half its damage: 48% of a weapon " ..
              "swing." },
        { name = "Relentless",
          text = "Your wake moves with its first target, instead of staying where it was cut." },
        { name = "Battlefield Claim",
          text = "Enemies the wake hits are claimed for 8 sec: their movement speed is reduced by 30% and " ..
              "they take 10% more damage from you." },
        { name = "Second Wind",
          text = "Each enemy the wake hits heals you for 1% of your maximum health." },
      },
      builds = {
        { name = "The Headsman", mods = { "Executioner's Cut", "Overpowering Echo", "Relentless" },
          text = "Every blow lands twice on the one that matters." },
        { name = "The Whirlwind", mods = { "Whirling Steel", "Aftershock", "Second Wind" },
          text = "Cleave the pack and keep standing." },
        { name = "The Long Road", mods = { "Raking Passage", "Bloodletting", "Battlefield Claim" },
          text = "Cut through the line and let them bleed." },
      },
    },
    { id = 29,
      name = "Rune of the Dawnbound Crusader",
      role = "Healer or Melee DPS (Crusader Strike, Holy Shock)",
      roles = { "HEALER", "DAMAGER" },
      icon = "Ability_Rune_DawnboundCrusader",
      keywords = "paladin retribution holy light crusader echo dawn vow beacon of light judgment mark echo earth " ..
          "shield flame shock dawnfire chain heal renew lava lash battle healer",
      slots = { "Doctrine", "Dawn", "Pilgrimage" },
      builtFrom = "Dawn Vow (Beacon of Light), Judgment",
      spentWith = "Judgment, Crusader Strike on your mark, Holy Shock",
      resource = "Your vow and your mark",
      core = "Beacon of Light becomes Dawn Vow (6 sec cooldown, free, off the global cooldown): vow yourself or an " ..
          "ally within 40 yards. Judgment, Crusader Strike or Holy Shock on an enemy marks it for 10 sec (the " ..
          "Dawn Mark debuff), and each of them (Holy Shock's heal too) sends a Dawn Echo from your vowed ally (from " ..
          "you if none), once every 3 sec. It heals the most injured ally within 10 yards of them for 140% of " ..
          "your power and strikes your marked enemy (within 20 yards of them) for 15% of your power as Holy " ..
          "damage. Your power is the higher of your Holy spell power and half your attack power. Your Doctrine " ..
          "changes the mix.",
      loop = "Vow your tank; Judgment, then Crusader Strike or Holy Shock: every echo heals and strikes.",
      mods = {
        { name = "Mercy",
          text = "The echo heals for 155% of your power." },
        { name = "Retribution",
          text = "The echo strikes your mark for 100% of your power and heals for 105%." },
        { name = "Communion",
          text = "Echoes take turns: a 155% heal with the 15% strike, then a 90% heal with a 100% strike." },
        { name = "Earthen Oath",
          text = "While your Earth Shield is on your vow, the echo heals for 140% of your power and shields your " ..
              "vow for 25% for 4 sec." },
        { name = "Crusader's Flame",
          text = "The echo strikes your mark for 80% of your power (50% more as Fire if your Flame Shock is on it) " ..
              "and heals for 105%." },
        { name = "Dawnwave",
          text = "The echo travels from your vow toward your mark, touching up to 3 on the way for 70% each " ..
              "(allies healed, enemies struck)." },
        { name = "Sunburst",
          text = "The echo also heals up to 2 more allies near your vow for 25% each." },
        { name = "Sacred Ground",
          text = "The echo leaves holy ground 4 yards wide at your vow for 4 sec: each second it heals one injured " ..
              "ally in it for 10% of your power." },
        { name = "Dawnfire",
          text = "The echo's strike deals 50% more and heals the most injured ally near your vow for all it dealt." },
        { name = "Chain of Grace",
          text = "Chain Heal on your vow makes your next echo within 6 sec also heal one more ally for 40%." },
        { name = "Steadfast",
          text = "Holy Shock leaves an afterimage on your vow for 6 sec: its next echo goes off again at 30%." },
        { name = "Passing the Torch",
          text = "Moving your Dawn Vow to another ally heals them for 30% of your power." },
        { name = "Shared Pilgrimage",
          text = "Once you or your vow move 8 yards, the next echo touches one more for 40% (the most injured " ..
              "again if no one else is hurt)." },
        { name = "Renewed Oath",
          text = "Every echo while your Renew is on your vow makes it last 2 sec longer (up to 6 sec for each " ..
              "cast)." },
        { name = "Searing Vow",
          text = "Lava Lash on your marked enemy sends an echo too (still once every 3 sec)." },
      },
      builds = {
        { name = "The Merciful", mods = { "Mercy", "Sunburst", "Steadfast" },
          text = "Every strike heals the ones beside your vow." },
        { name = "The Crusader", mods = { "Retribution", "Dawnwave", "Shared Pilgrimage" },
          text = "The dawn burns a path to your mark." },
        { name = "The Pilgrim", mods = { "Communion", "Sacred Ground", "Passing the Torch" },
          text = "Heal and strike by turns, wherever you go." },
      },
    },
    { id = 30,
      name = "Rune of the Hollow Congregation",
      role = "Ranged DPS (Mind Flay, Mind Blast)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_HollowCongregation",
      keywords = "priest shadow mind flay echoes spirits corruption moonfire shadow bolt frostbolt drain soul renew " ..
          "dot patch",
      slots = { "Congregation", "Sermon", "Command" },
      builtFrom = "Mind Flay",
      spentWith = "Mind Blast",
      resource = "Hollow Echoes, up to 3",
      core = "Mind Flay calls a Hollow Echo to your side for 10 sec (3 at most): it follows you and channels a " ..
          "weaker Mind Flay on your target (45% of a tick), 5% more for each of your damage over time effects on " ..
          "that target (up to 5). Mind Blast turns every echo on its target in a barrage of 3 bolts, 60% of a tick " ..
          "each. Shadow Word: Pain: a barrage ending on your Pain target leaves a patch dealing 18% of your spell " ..
          "power each second to up to 5 enemies for 4 sec. Corruption: the first bolt of each barrage also strikes " ..
          "another enemy with your Corruption within 8 yards for half.",
      loop = "Flay to gather your echoes, then Mind Blast to unleash them.",
      mods = {
        { name = "Following Shadows",
          text = "Your echoes follow you, and their Mind Flay deals 15% more damage." },
        { name = "Haunted Ground",
          text = "Your echoes stay where they were called, reach 10 yards farther (50 yards), and their Mind Flay " ..
              "deals 20% more damage." },
        { name = "Possession",
          text = "Each echo keeps to the enemy it was called for and follows it, and their Mind Flay deals 20% " ..
              "more damage." },
        { name = "Plague Sermon",
          text = "Barrage bolts deal 20% more damage to your Corruption target." },
        { name = "Moonlit Congregation",
          text = "An echo's Mind Flay on your Moonfire target also deals 10% of your spell power as Arcane damage, " ..
              "once every 2 sec for each echo." },
        { name = "Unison",
          text = "Mind Blast's barrage lands all at once and deals 20% more damage: 72% of a Mind Flay " ..
              "tick's damage per bolt." },
        { name = "Dissonance",
          text = "Your echoes spread out over enemies with your Shadow Word: Pain on them, your target " ..
              "first." },
        { name = "Accusation",
          text = "Instead of bolts, each echo screams through up to 5 enemies on the way to your target, " ..
              "dealing 90% of a Mind Flay tick's damage to each." },
        { name = "Devouring Command",
          text = "A Shadow Bolt hit turns one echo on its target with a Shadow hit of 30% of your spell power, once " ..
              "every 8 sec. No barrage." },
        { name = "Frostbound Sermon",
          text = "A Frostbolt hit on an echo's target makes that echo's next barrage also strike one other enemy " ..
              "within 8 yards with each bolt, for half." },
        { name = "Last Word",
          text = "When a Hollow Echo fades, it strikes its target for 3 Mind Flay ticks at once." },
        { name = "Procession",
          text = "Mind Blast moves your echoes beside its target, and the first bolt of each barrage deals 30% more " ..
              "damage." },
        { name = "Silent Witness",
          text = "While you move, your echoes' Mind Flay deals 25% more damage." },
        { name = "Feeding the Void",
          text = "While you channel Drain Soul on an echo's target, that echo's Mind Flay deals 20% more damage." },
        { name = "Renewed Witness",
          text = "A barrage completed while your Renew is on you heals you for 30% of your spell power, once every " ..
              "8 sec." },
      },
      builds = {
        { name = "The Choir", mods = { "Following Shadows", "Unison", "Procession" },
          text = "Your congregation at your side, one voice." },
        { name = "The Plague of Whispers", mods = { "Possession", "Dissonance", "Silent Witness" },
          text = "Spread your echoes over every enemy you have cursed." },
        { name = "The Last Rites", mods = { "Haunted Ground", "Accusation", "Last Word" },
          text = "Line them up and scream them down." },
      },
    },
    { id = 31,
      name = "Rune of the Shattered Sun",
      role = "Ranged DPS (Fireball, Frostbolt)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_ShatteredSun",
      keywords = "mage fire frost arcane shards shatter explosion fireball frostbolt frostfire sunshard fracture " ..
          "broken core collapse ice lance flame shock moonfire chain lightning frostfire bolt",
      slots = { "Sunshard", "Fracture", "Collapse" },
      builtFrom = "Fireball",
      spentWith = "Frostbolt, then Fireball",
      resource = "Sunshards, in up to 5 enemies",
      core = "Fireball embeds a Sunshard in its target for 10 sec; up to 5 enemies hold one (a new one replaces " ..
          "the oldest). Frostbolt on a shard fractures it: 90% of your spell power as Frostfire damage to its host " ..
          "and 55% to every other enemy within 8 yards (up to 4), and the host's core breaks for 8 sec. Your next " ..
          "Fireball on a Broken Core collapses it: 60% of your spell power as Fire damage to the host and up to 4 " ..
          "enemies within 6 yards of it, and every enemy the collapse hits takes a new Sunshard. Ice Lance on a " ..
          "Broken Core also deals 35% of your spell power as Frost damage, once a core. A fracture on your Flame " ..
          "Shock target makes it last 2 sec longer (up to 6 sec for each cast).",
      loop = "Fireball, then Frostbolt at each shard host, then Fireball on a Broken Core to shard them all again.",
      mods = {
        { name = "Twin Suns",
          text = "A fracture embeds a Sunshard in every enemy it splashes that holds none. Alone, fractures deal " ..
              "25% more to their host." },
        { name = "Orbiting Sun",
          text = "2 sec after a fracture, its shard swings back and strikes the host again for 35% of its damage." },
        { name = "Solar Anchor",
          text = "A Sunshard stays where its host stood for 10 sec: Frostbolt on any enemy within 6 yards of it " ..
              "fractures it, for 30% more to the host." },
        { name = "Lunar Shard",
          text = "A fracture on your Moonfire target also deals 45% of your spell power as Arcane damage to it and " ..
              "to every enemy the fracture splashes." },
        { name = "Storm Shard",
          text = "Chain Lightning embeds a Sunshard in every enemy it strikes; their fractures also deal 65% of " ..
              "your spell power as Nature damage to the host." },
        { name = "Splinterstorm",
          text = "A fracture also bursts in a 12-yard cone away from you: up to 4 other enemies in it take 60% of " ..
              "the host's damage. Alone, the host takes 25% more." },
        { name = "Solar Lance",
          text = "A fracture also pierces up to 3 enemies behind its host within 15 yards for 110% of the host's " ..
              "damage. Alone, the host takes 25% more." },
        { name = "Scalding Ground",
          text = "A fracture leaves scalding ground 6 yards wide for 4 sec: 11% of your spell power as Frostfire " ..
              "damage each second to up to 5 enemies." },
        { name = "Frozen Flash",
          text = "Ice Lance fractures a Sunshard too, once every 6 sec." },
        { name = "Flame Burst",
          text = "A fracture on your Flame Shock target spreads it to every enemy the fracture splashes, once " ..
              "every 6 sec, and fractures deal 25% more to a host with your Flame Shock." },
        { name = "Implosion",
          text = "The collapse deals 50% more damage." },
        { name = "Chain Reaction",
          text = "The collapse fractures one other Sunshard within 8 yards, at half damage. With none, it strikes " ..
              "its host for half a fracture." },
        { name = "Second Sunrise",
          text = "1 sec after the collapse, it strikes again for 60% of its damage on every enemy it hit." },
        { name = "Shattering Lance",
          text = "Ice Lance on a Broken Core deals 70% of your spell power, and to up to 2 other enemies within 6 " ..
              "yards; your next Fireball within 6 sec casts 20% faster." },
        { name = "Frostfire Collapse",
          text = "Frostfire Bolt does both halves: on a Sunshard it fractures it, on a Broken Core it collapses it " ..
              "(and embeds), each 15% stronger." },
      },
      builds = {
        { name = "The Twin Suns", mods = { "Twin Suns", "Scalding Ground", "Chain Reaction" },
          text = "Shards everywhere, ground ablaze." },
        { name = "The Lance", mods = { "Orbiting Sun", "Solar Lance", "Implosion" },
          text = "One host, broken hard." },
        { name = "The Frostfire Mage", mods = { "Solar Anchor", "Splinterstorm", "Second Sunrise" },
          text = "Fire and frost across the pack." },
      },
    },
    { id = 32,
      name = "Rune of the Spectral Blade",
      role = "Melee DPS (Rogue)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_SpectralBlade",
      keywords = "rogue phantom shadow assassin finisher combo points eviscerate bleed physical backstab sinister " ..
          "strike shadow word pain icy touch flame shock hunters mark corruption renew rend",
      slots = { "Execution Style", "Timing", "Aftermath" },
      builtFrom = "Your combo points",
      spentWith = "Eviscerate",
      resource = "Phantom strikes",
      core = "Eviscerate calls a phantom assassin behind its victim. 0.6 sec later it strikes for 290% of " ..
          "Eviscerate's damage, and your Energy regenerates 100% faster for 8 sec. Its strike also sweeps up to 2 " ..
          "other enemies within 8 yards for 30% of it. The phantom cannot critically strike and triggers nothing, " ..
          "poisons included. More combo points, a bigger Eviscerate, a bigger phantom. Backstab marks its target " ..
          "for 6 sec: the phantom spends the mark for 25% more damage. After the phantom strikes, your next " ..
          "Sinister Strike within 6 sec costs 10 less Energy. Shadow Word: Pain: the phantom on " ..
          "your Pain target leaves Phantom Wound, 20% of its damage over 6 sec.",
      loop = "Build combo points, then Eviscerate: your blow, then the phantom's.",
      mods = {
        { name = "Executioner",
          text = "The phantom deals 30% more damage: 377% of Eviscerate's damage." },
        { name = "Thousand Cuts",
          text = "The phantom strikes 3 times, 0.2 sec apart, for 334% of Eviscerate's damage in all (each " ..
              "sweeping)." },
        { name = "Shadow Cleave",
          text = "The phantom's sweep reaches up to 3 other enemies for 40% of its strike (116% of Eviscerate's " ..
              "damage each) instead of 2 for 30%." },
        { name = "Frost Phantom",
          text = "The phantom on your Frost Fever target also deals 20% of your attack power as Frost damage." },
        { name = "Flame Phantom",
          text = "The phantom on your Flame Shock target also deals 20% of your spell power as Fire damage." },
        { name = "Fatal Opening",
          text = "The phantom strikes 0.1 sec after Eviscerate instead of 0.6, and your next Sinister Strike, " ..
              "Backstab, Hemorrhage or Ghostly Strike within 6 sec costs 10 less Energy." },
        { name = "Perfect Ambush",
          text = "The phantom waits 2 sec, then strikes 30% harder: 377% of Eviscerate's damage." },
        { name = "Open Wound",
          text = "The phantom leaves a bleed instead: 348% of Eviscerate's damage over 4 sec (its sweep too). " ..
              "Refreshed, never stacked." },
        { name = "Marked Execution",
          text = "The phantom on your Hunter's Mark target also strikes one other enemy within 8 yards for half its " ..
              "damage." },
        { name = "Corrupted Blade",
          text = "The phantom on your Corruption target leaves 25% of its damage as Shadow damage over 6 sec." },
        { name = "Death Follows",
          text = "If its victim dies first, the phantom strikes the nearest enemy within 10 yards." },
        { name = "Vanishing Act",
          text = "When the phantom strikes, your movement speed rises by 30% for 3 sec." },
        { name = "Marked for Murder",
          text = "Your Backstab's mark makes the phantom deal 40% more damage instead of 25%." },
        { name = "Restoring Phantom",
          text = "The phantom's strike while your Renew is on you heals you for 30% of your spell power, once every " ..
              "10 sec." },
        { name = "Bleeding Follow-Through",
          text = "The phantom's strike on your Rend target makes your next Sinister Strike within 6 sec deal 20% " ..
              "more damage." },
      },
      builds = {
        { name = "The Headsman", mods = { "Executioner", "Perfect Ambush", "Marked for Murder" },
          text = "One victim, one huge blow." },
        { name = "The Shadow Dance", mods = { "Shadow Cleave", "Fatal Opening", "Death Follows" },
          text = "Cut through a whole pack." },
        { name = "The Bleeding Edge", mods = { "Thousand Cuts", "Open Wound", "Vanishing Act" },
          text = "Bleed them and slip away." },
      },
    },
    { id = 33,
      name = "Rune of the Wild Hunt",
      role = "DPS (Hunter, with a pet)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_WildHunt",
      keywords = "hunter pet beast spectral wolf companion summon kill command multi-shot bleed physical hunter's " ..
          "mark arcane shot icy touch frost fever lightning bolt mend pet",
      slots = { "Spectral Beast", "The Hunt", "Final Attack" },
      builtFrom = "Your pet",
      spentWith = "Kill Command, Bestial Wrath, Multi-Shot",
      resource = "Spectral Beasts, up to 8",
      core = "Kill Command unleashes a Spectral Beast in your pet's likeness on its target for 10 sec, as well as " ..
          "empowering your pet. Multi-Shot looses a Spectral Beast at each enemy it hits (10 sec). Each beast bites " ..
          "its prey every 1.5 sec for 11% of your ranged attack power and tears up to 2 other enemies within 5 " ..
          "yards of it for 90% as much. Up to 8 hunt at once (a new one sends the oldest away). When its prey dies, " ..
          "a beast hunts on: your target, else the nearest enemy. During Bestial Wrath, Kill Command recovers in 5 " ..
          "sec and a beast joins the hunt every second for 4 sec. Needs a living pet and an enemy. Hunter's Mark: " ..
          "beasts deal 15% more to your marked target. Arcane Shot on a beast's prey makes the next bite there deal " ..
          "20% more (6 sec).",
      loop = "Multi-Shot and Kill Command whenever they are ready; Bestial Wrath to unleash the whole pack.",
      mods = {
        { name = "Alpha Predator",
          text = "Spectral Beasts bite and tear 25% harder." },
        { name = "Pack Ravager",
          text = "A beast's tear reaches up to 3 other enemies, for 80% of its bite." },
        { name = "Ghostfang",
          text = "Each bite and tear makes its target bleed for 10% of it every second for 4 sec. Refreshed, never " ..
              "stacked." },
        { name = "Marked Alpha",
          text = "Beasts deal 50% more to your marked target instead of 15%." },
        { name = "Frostfang",
          text = "Bites on your Frost Fever target also deal 2.5% of your ranged attack power as Frost damage." },
        { name = "Fixed Prey",
          text = "Spectral Beasts bite their first prey 20% harder (they hunt on when it dies)." },
        { name = "Long Hunt",
          text = "Spectral Beasts hunt for 14 sec instead of 10 (Bestial Wrath's for 6 instead of 4)." },
        { name = "Scattering Volley",
          text = "Multi-Shot hits up to 4 enemies, a beast at each." },
        { name = "Arcane Hunt",
          text = "Arcane Shot's empowered bite deals 80% more instead of 20%." },
        { name = "Storm Hunt",
          text = "Lightning Bolt sends your beasts to its target, their next bite adding 20% of your spell power as " ..
              "Nature damage, once every 6 sec." },
        { name = "Final Pounce",
          text = "As a Spectral Beast fades, it pounces for 150% of a bite (and tears)." },
        { name = "Frenzied Farewell",
          text = "As a Spectral Beast fades, it bites 4 times in a flurry, 40% of a bite each (each tearing)." },
        { name = "Parting Howl",
          text = "As a Spectral Beast fades, Multi-Shot comes back 1 sec sooner." },
        { name = "Marked Finale",
          text = "As a Spectral Beast fades, it pounces your marked target for 45% of your ranged attack power, and " ..
              "up to 2 enemies within 5 yards for half of that." },
        { name = "Healing Companion",
          text = "As a Spectral Beast fades with your Mend Pet on your pet, it heals your pet for 5% of its health " ..
              "and bites for 40% of your ranged attack power (tearing)." },
      },
      builds = {
        { name = "The Alpha", mods = { "Alpha Predator", "Fixed Prey", "Final Pounce" },
          text = "One prey, torn apart." },
        { name = "The Pack", mods = { "Pack Ravager", "Scattering Volley", "Frenzied Farewell" },
          text = "Tear through every enemy near." },
        { name = "The Huntmaster", mods = { "Ghostfang", "Long Hunt", "Parting Howl" },
          text = "A longer hunt, a faster volley." },
      },
    },
    { id = 34,
      name = "Rune of Arcane Mind",
      role = "Ranged DPS (Mage, Arcane)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_ArcaneMind",
      keywords = "mage arcane blast missiles insight channel mana burst volley lightning bolt starfire frostbolt " ..
          "explosion fire blast barrage",
      slots = { "Invocation", "Manifestation", "Adaptation" },
      builtFrom = "Arcane Blast",
      spentWith = "Arcane Missiles",
      resource = "Arcane Insight, up to 4",
      core = "Arcane Blast grants 1 Arcane Insight (15 sec, renewed by each one; up to 4). At 3 or more, your next " ..
          "Arcane Missiles spends it all: it costs no mana, and its Insight volley flies with the channel: 2 " ..
          "Insight missiles for each Insight spent, each dealing 75% of an Arcane Missile's damage. The empowered " ..
          "channel's own missiles are Insight too. Interrupting the channel loses the rest of the volley. " ..
          "Finishing an empowered Arcane Missiles makes your next Arcane Blast within 6 sec instant. Arcane " ..
          "Explosion that hits 3 or more enemies grants 1 Insight (once a cast). Arcane Barrage spends up to 2 " ..
          "Insight: 15% more damage for each, and one other enemy within 8 yards hit for 30% of it for each. " ..
          "Lightning Bolt: a hit grants 1 Insight, once every 8 sec.",
      loop = "Arcane Blast until Insight reaches 3, then Arcane Missiles.",
      mods = {
        { name = "Accelerated Thought",
          text = "Every third Arcane Blast that hits grants 2 Insight instead of 1." },
        { name = "Expanding Intellect",
          text = "A critical Arcane Blast grants 2 more Insight; a critical Arcane Explosion 1 more." },
        { name = "Patient Calculation",
          text = "Insight stacks to 6. Spending 5 or 6 still fires 8 missiles, but each deals 30% more for each " ..
              "Insight above 4 (6: 60% more)." },
        { name = "Storm Conduit",
          text = "A Lightning Bolt hit on an enemy your Arcane Blast hit in the last 15 sec makes your next " ..
              "Insight volley deal 50% more damage (8 sec)." },
        { name = "Starfall Equation",
          text = "A Starfire hit grants 2 Insight, once every 6 sec, and your next Arcane Blast within 6 sec deals " ..
              "50% more damage." },
        { name = "Focused Intention",
          text = "Insight missiles deal 25% more damage to their target." },
        { name = "Fractured Thought",
          text = "Each Insight missile also hits up to 2 other enemies within 8 yards of its target for 35% of its " ..
              "damage. With none near, it deals 25% more instead." },
        { name = "Lingering Equation",
          text = "The Insight missiles leave Arcane Echo on their target: 40% of their damage again, over 6 sec. A " ..
              "new Echo keeps what is left of the last." },
        { name = "Missile Shards",
          text = "A Frostbolt hit grants 1 Insight (once every 8 sec) and readies your next volley (15 sec): it " ..
              "fires 4 more Insight missiles, and its first one also hits 2 other enemies within 8 yards for half." },
        { name = "Arcane Charge",
          text = "Finishing an empowered Arcane Missiles charges you for 6 sec: your next Arcane Blast also " ..
              "strikes for 60% of your spell power, or your next Arcane Explosion bursts for 30% of your spell " ..
              "power on up to 5 enemies within 8 yards." },
        { name = "Unbound Mind",
          text = "An empowered Arcane Missiles does not channel: it fires only its Insight missiles, one every 0.3 " ..
              "sec, 10% stronger, and you keep casting." },
        { name = "Mental Reserves",
          text = "Finishing an empowered Arcane Missiles restores 3% of your maximum mana, and your Arcane Blasts " ..
              "deal 30% more for 6 sec." },
        { name = "Overclocked Intellect",
          text = "The Insight missiles all fly as the channel starts, 0.15 sec apart, and deal 20% more damage." },
        { name = "Kindled Thought",
          text = "A Fire Blast within 6 sec of finishing an empowered Arcane Missiles fires 4 Insight missiles at " ..
              "its target." },
        { name = "Shocking Clarity",
          text = "Finishing an empowered Arcane Missiles while your Lightning Shield is up sends a bolt of 20% of " ..
              "your spell power as Nature damage at its target for each Insight spent." },
      },
      builds = {
        { name = "The Focus", mods = { "Accelerated Thought", "Focused Intention", "Unbound Mind" },
          text = "Quick Insight, a heavy volley, cast on the move." },
        { name = "The Storm", mods = { "Expanding Intellect", "Fractured Thought", "Mental Reserves" },
          text = "Build on packs, spread the volley." },
        { name = "The Patient", mods = { "Patient Calculation", "Lingering Equation", "Overclocked Intellect" },
          text = "Bank Insight, spend it in one burst." },
      },
    },
    { id = 35,
      name = "Rune of the Splintered Crown",
      role = "Ranged DPS (Mage, Frost)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_SplinteredCrown",
      keywords = "mage frost frostbolt icicle ice shard splinter volley crown ice lance cone of cold blizzard " ..
          "hailstorm frostbite howling blast icy touch frost shock slow frozen field avalanche",
      slots = { "Formation", "Winter", "Arctic Force" },
      builtFrom = "Frostbolt",
      spentWith = "Ice Lance",
      resource = "Splinters, up to 15",
      core = "A Frostbolt that hits forms an Icicle in the crown above you: 1 sec later it strikes the same enemy " ..
          "for 40% of that Frostbolt's damage (up to 5 wait at once; one whose target dies melts). Ice Lance: a hit " ..
          "looses 2 Icicles at its target, 25% of your power each (your Frost spell power, or half your attack " ..
          "power if higher). Every Icicle that strikes leaves Frostbite for 6 sec (your Frostbolt and Ice Lance " ..
          "deal 20% more to that enemy) and adds a Splinter to your crown, shown as an Icicle in the ring above " ..
          "your head. At 15 Splinters, your next Ice Lance unleashes the Crown Volley: the ring's 15 Icicles, 30% " ..
          "of your power each, split among its target and every enemy within 10 yards of it (a lone target takes " ..
          "them all). The crown then starts again.",
      loop = "Frostbolt to form Icicles, Ice Lance to loose them; at 15 Splinters, Ice Lance unleashes the crown.",
      mods = {
        { name = "Howling Icicles",
          text = "Howling Blast looses an Icicle at each enemy it hits (up to 5), 15% of your power each." },
        { name = "Icy Grasp",
          text = "Icy Touch forms 2 Icicles above you: 1 sec later they strike its target for 25% of your power " ..
              "each." },
        { name = "Frost Shards",
          text = "Frost Shock looses 2 Icicles at its target, 25% of your power each, and each adds 2 Splinters " ..
              "instead of 1." },
        { name = "Hailstorm",
          text = "Every second of Blizzard's channel looses an Icicle at the enemy it damaged with the most health, " ..
              "20% of your power." },
        { name = "Cone of Icicles",
          text = "Cone of Cold looses an Icicle at each enemy it hits (up to 5), 15% of your power each." },
        { name = "Glacial Spear",
          text = "Frostbolt's Icicles deal 50% more: 60% of the Frostbolt's damage." },
        { name = "Splintering Ice",
          text = "Your Icicles also hit up to 2 other enemies within 8 yards for half their damage. With no other " ..
              "enemy that close, they deal 30% more instead. Not the Crown Volley's." },
        { name = "Permafrost",
          text = "Your Icicles slow their enemy by 20% for 3 sec and deal 25% more to a slowed enemy." },
        { name = "Deepening Frostbite",
          text = "Frostbite stacks up to 5 times: your Frostbolt and Ice Lance deal 10% more to that enemy for each " ..
              "stack beyond the first (60% more at 5)." },
        { name = "Brittle",
          text = "Your Icicles deal 50% more to a rooted or frozen enemy (Frost Nova, Freeze) and to one below 35% " ..
              "health." },
        { name = "Avalanche",
          text = "The Crown Volley's Icicles deal 45% of your power each instead of 30%." },
        { name = "Shatterpoint",
          text = "All 15 of the Crown Volley's Icicles strike Ice Lance's target, 30% more each." },
        { name = "Frozen Field",
          text = "The Crown Volley freezes the ground where it strikes for 6 sec: enemies within 8 yards of it take " ..
              "10% of your power every second and are slowed by 50%." },
        { name = "Refreeze",
          text = "After the Crown Volley, your crown starts again with 5 Splinters." },
        { name = "Cold Front",
          text = "The Crown Volley makes your next 2 Frostbolts within 15 sec instant." },
      },
      builds = {
        { name = "The Avalanche", mods = { "Howling Icicles", "Splintering Ice", "Avalanche" },
          text = "Howling Blast through the pack, then the volley on all of it." },
        { name = "The Spear", mods = { "Icy Grasp", "Glacial Spear", "Shatterpoint" },
          text = "One enemy, one great volley." },
        { name = "The Permafrost", mods = { "Frost Shards", "Permafrost", "Frozen Field" },
          text = "Slow them, splinter them, freeze the ground under them." },
      },
    },
    { id = 36,
      name = "Rune of Phoenix Wake",
      role = "Ranged DPS (Mage, Fire)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_PhoenixWake",
      keywords = "mage fire pyroblast fire blast phoenix ember bird burn trail flock flame shock lava burst " ..
          "flamestrike scorch nest impact",
      slots = { "Phoenix", "Flight", "Wake" },
      builtFrom = "Pyroblast",
      spentWith = "Fire Blast",
      resource = "A Phoenix Ember, 8 sec",
      core = "Pyroblast leaves a Phoenix Ember on its target for 8 sec (one at a time: a new Pyroblast moves it). " ..
          "Fire Blast on that target calls the phoenix: it dives from the sky above you onto the target at 20 " ..
          "yards a second, burning up to 4 enemies under its path for 25% of that Pyroblast's damage each. It " ..
          "strikes the target for 50%, and its impact burns every other enemy within 8 yards (up to 4) for 40%. " ..
          "Every enemy the strike or the impact hits burns with Phoenix Burn, 30% of your spell power over 6 sec. " ..
          "Pyroblast deals 15% more to a target with your Phoenix Burn. Flame Shock: crossing your Flame Shock " ..
          "target, the phoenix erupts for 20% of your spell power on up to 3 enemies within 6 yards (once a " ..
          "phoenix). Alone: no other enemy within 8 yards of the phoenix's target.",
      loop = "Pyroblast, then Fire Blast the same target; the phoenix burns the enemies between you and it, and " ..
          "about it.",
      mods = {
        { name = "Sun Talon",
          text = "The phoenix strikes the Ember's target for 35% more: 68% of the Pyroblast's damage." },
        { name = "Broadwing",
          text = "The phoenix's path is 6 yards wide instead of 3; enemies under it take 35% of the Pyroblast's " ..
              "damage, and its impact 50% instead of 40%." },
        { name = "Ashen Flock",
          text = "Three phoenixes dive instead, each with 40% of the damage (120% in all). Each one whose flight " ..
              "ends makes your next Pyroblast cast 5% faster, up to 15%, for 6 sec." },
        { name = "Flamekeeper",
          text = "Released on your Flame Shock target, the phoenix strikes it 35% harder." },
        { name = "Lava Flock",
          text = "A Lava Burst hit on the Ember's target adds one more bird to that phoenix, with 60% of its " ..
              "damage (one for each Ember)." },
        { name = "Homeward Flame",
          text = "The phoenix dives twice as fast, 40 yards a second. When its flight ends, Fire Blast's cooldown " ..
              "is 2 sec shorter." },
        { name = "Death Spiral",
          text = "After its strike, the phoenix circles the Ember's target for 2 sec, then strikes it again for " ..
              "35% of the Pyroblast's damage." },
        { name = "Wild Flight",
          text = "After its strike, the phoenix swoops through up to 2 other enemies within 10 yards of the " ..
              "Ember's target, striking each for 40% of the Pyroblast's damage. Alone, it strikes its target 30% " ..
              "harder." },
        { name = "Blazing Path",
          text = "The first time each bird flies through your Flamestrike, it deals 40% of your spell power as " ..
              "Fire damage to up to 4 enemies in it. Alone, it strikes its target 25% harder." },
        { name = "Hot Pursuit",
          text = "A Scorch hit on the Ember's target makes all of your next phoenix's hits deal 30% more (8 sec)." },
        { name = "Scorched Earth",
          text = "The phoenix leaves a trail of fire for 4 sec: up to 5 enemies on it burn for 12% of the " ..
              "Pyroblast's damage every second. Trails don't stack." },
        { name = "Clinging Embers",
          text = "Enemies the phoenix strikes burn for 40% more of that hit over 6 sec. A new burn keeps what is " ..
              "left of the last." },
        { name = "Rebirth",
          text = "When the phoenix's flight ends, it bursts for 30% of the Pyroblast's damage to up to 5 enemies " ..
              "within 6 yards of it. A flock bursts once." },
        { name = "Wildfire Return",
          text = "When the phoenix's flight ends, your Flame Shock on its target spreads to up to 4 enemies within " ..
              "8 yards, and its impact deals 30% more to enemies with your Flame Shock. Alone, it strikes your " ..
              "Flame Shock target 35% harder." },
        { name = "Phoenix Nest",
          text = "When the phoenix's flight ends, it leaves a nest of fire 6 yards wide for 6 sec: every second, " ..
              "6% of the Pyroblast's damage to up to 5 enemies in it." },
      },
      builds = {
        { name = "The Sun", mods = { "Sun Talon", "Homeward Flame", "Scorched Earth" },
          text = "Fast, hard, a road of fire." },
        { name = "The Pyre", mods = { "Broadwing", "Death Spiral", "Clinging Embers" },
          text = "Wide burns that linger." },
        { name = "The Flock", mods = { "Ashen Flock", "Wild Flight", "Rebirth" },
          text = "Three birds, everywhere at once." },
      },
    },
    { id = 37,
      name = "Rune of Astral Horizon",
      role = "Ranged DPS (Mage, Arcane)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_AstralHorizon",
      keywords = "mage arcane barrage orb star bolt cleave pierce explosion field arcane blast arcane explosion " ..
          "burst lightning bolt moonfire arcane missiles fire blast unstable binary",
      slots = { "Orbit", "Discharge", "Ending" },
      builtFrom = "Arcane Barrage",
      spentWith = "The Orb fires on its own",
      resource = "One Arcane Orb, 6 sec",
      core = "Arcane Barrage also sets an Arcane Orb loose, at most once every 12 sec. It flies at your target " ..
          "until it reaches an enemy, then drifts on slowly; for 6 sec it fires a bolt every second at that target " ..
          "(else the nearest enemy) within 10 yards of it, for 20% of the Barrage's damage. Each bolt bursts as it " ..
          "hits: every other enemy within 6 yards of its target (up to 4) takes 60% of the bolt. As it is set " ..
          "loose it strikes your target for one bolt. A new Orb replaces the last. Arcane Blast on the Orb's " ..
          "target makes its next bolt deal 35% more. Arcane Explosion within 8 yards of the Orb pulses for a bolt " ..
          "on up to 5 enemies near it, once every 4 sec.",
      loop = "Arcane Barrage whenever the Orb is ready; fight around it while its bolts burst through the pack.",
      mods = {
        { name = "Wandering Star",
          text = "Each enemy the Orb passes through takes two bolts' damage (40% of the Barrage's damage), once " ..
              "(up to 5)." },
        { name = "Event Horizon",
          text = "The Orb flies to its target's position and stays there. Its bolts deal 20% more to enemies " ..
              "within 5 yards of it." },
        { name = "Satellite",
          text = "The Orb circles you, 4 yards out, for 8 sec instead of 6, and its bolts reach 40 yards instead " ..
              "of 10." },
        { name = "Orbital Lightning",
          text = "A Lightning Bolt hit on the Orb's target commands a strike of three bolts' worth of Nature " ..
              "damage (it bursts like a bolt), once every 4 sec." },
        { name = "Starward Satellite",
          text = "The Orb's bolts deal 30% more to your Moonfire target, and their bursts spread that Moonfire to " ..
              "the enemies they hit." },
        { name = "Astral Focus",
          text = "Bolts deal 20% more to the Orb's target." },
        { name = "Constellation",
          text = "Each bolt also strikes up to 2 other enemies in range for 50% of its damage. Alone, it strikes " ..
              "its target again for 35%." },
        { name = "Prismatic Lance",
          text = "Each bolt becomes a lance that also pierces up to 3 enemies behind its target, for 80% of its " ..
              "damage. Alone, bolts deal 15% more." },
        { name = "Arcane Resonance",
          text = "While the Orb is out, each Arcane Missile that hits its target makes the Orb fire a bolt too (up " ..
              "to 5 a channel)." },
        { name = "Distant Spark",
          text = "A Fire Blast hit on the Orb's target makes the Orb flare: two bolts' worth to every enemy within " ..
              "8 yards of it, once every 8 sec." },
        { name = "Supernova",
          text = "When the Orb's time ends, it explodes for 90% of the Barrage's damage (4.5 bolts) to up to 5 " ..
              "enemies within 8 yards." },
        { name = "Dying Light",
          text = "When the Orb's time ends, it fires 3 last bolts at your target (else its own), each 26% of the " ..
              "Barrage's damage, bursting like any bolt." },
        { name = "Astral Remnant",
          text = "When the Orb's time ends, it leaves a field 6 yards wide for 6 sec: every second, 80% of a " ..
              "bolt's damage to up to 5 enemies in it." },
        { name = "Unstable Orb",
          text = "Each Arcane Blast hit on the Orb's target (and Arcane Explosion near it, at most every 2 sec) " ..
              "charges it, up to 5. When its time ends, it bursts for 1.5 bolts a charge on up to 5 enemies within " ..
              "8 yards." },
        { name = "Binary Star",
          text = "When the Orb's time ends, a smaller Orb splits off and fires 4 more bolts, one a second, at 85% " ..
              "(they burst too)." },
      },
      builds = {
        { name = "The Comet", mods = { "Wandering Star", "Astral Focus", "Supernova" },
          text = "Through the pack, then a nova." },
        { name = "The Star", mods = { "Event Horizon", "Constellation", "Dying Light" },
          text = "A fixed star raining bolts." },
        { name = "The Moon", mods = { "Satellite", "Prismatic Lance", "Astral Remnant" },
          text = "At your side, lancing the line." },
      },
    },
    { id = 38,
      name = "Rune of Guiding Light",
      role = "Healer (Priest)",
      roles = { "HEALER" },
      icon = "Ability_Rune_GuidingLight",
      keywords = "priest holy heal healer tank prayer of mending flash heal greater heal star shield renew earth " ..
          "shield rejuvenation chain heal holy shock riptide",
      slots = { "Radiance", "Guidance", "Farewell" },
      builtFrom = "Prayer of Mending",
      spentWith = "Greater Heal",
      resource = "One Guiding Star, 12 sec",
      core = "Prayer of Mending places a Guiding Star on its target instead, for 12 sec. Every 2 sec it heals its " ..
          "bearer for a pulse: 45% of a Prayer of Mending. Each pulse on the same bearer heals 10% more than the " ..
          "last, up to 30% more; a new star placed on the same ally keeps what it has grown. It arrives with a " ..
          "pulse. Only Greater Heal on another party member moves the star (at most once every 3 sec), healing " ..
          "them on arrival for a pulse; moving it starts the growth over. Renew: the star's pulses on your " ..
          "Renew target heal 15% more. Greater Heal: moving the star shields its new bearer for 30% of your spell " ..
          "power (6 sec). Earth Shield: the star arriving on your Earth Shield target also heals one injured ally " ..
          "within 10 yards for 30% of your spell power.",
      loop = "Prayer of Mending on the tank and keep it there; Greater Heal only when the star must go elsewhere.",
      mods = {
        { name = "Steady Light",
          text = "The star's pulses heal 30% more." },
        { name = "Shared Light",
          text = "Each pulse also heals the most injured other ally within 10 yards for 50% of it." },
        { name = "Sheltering Light",
          text = "Once the star has grown in full, each pulse and arrival also shields its bearer for 50% of its " ..
              "healing for 6 sec." },
        { name = "Earthen Star",
          text = "Each pulse on your Earth Shield target also heals one injured ally within 10 yards for 25% of " ..
              "your spell power. No Earth Shield charge is used." },
        { name = "Moonlit Star",
          text = "Pulses on your Rejuvenation target heal 35% more and make that Rejuvenation last 1 sec longer, " ..
              "up to 4 sec for each cast." },
        { name = "Rising Star",
          text = "The star grows up to 60% instead of 30%." },
        { name = "Quickened Light",
          text = "Flash Heal on the star's bearer makes it pulse at once (its timer kept), once every 4 sec." },
        { name = "Seeking Light",
          text = "Every third pulse also heals the most injured ally within 15 yards of the bearer for a pulse. If " ..
              "the bearer dies, the star moves on to that ally." },
        { name = "Chain Guidance",
          text = "Chain Heal on the star's bearer carries its light: each ally it jumps to is healed for 75% of a " ..
              "pulse." },
        { name = "Holy Passage",
          text = "Holy Shock on the star's bearer makes it pulse at once for 90%." },
        { name = "Final Benediction",
          text = "When the star's 12 sec end, it heals its bearer for 2.5 pulses, as grown, at once." },
        { name = "Afterglow",
          text = "When the star's 12 sec end, it leaves Afterglow on its bearer: 3.25 pulses, as grown, of " ..
              "healing over 8 sec." },
        { name = "Parting Grace",
          text = "When the star's 12 sec end, it shields its bearer for 2.5 pulses, as grown (6 sec), and they " ..
              "move 30% faster for 3 sec." },
        { name = "Tidal Farewell",
          text = "When the star's 12 sec end, it heals its bearer for 2.5 pulses, as grown, and renews your " ..
              "Riptide on them in full (or places it, if you know Riptide)." },
        { name = "Renewed Farewell",
          text = "When the star's 12 sec end, it heals its bearer for 2.5 pulses, as grown, and renews your " ..
              "Renew on them in full (or places it, if you know Renew)." },
      },
      builds = {
        { name = "The Beacon", mods = { "Steady Light", "Rising Star", "Final Benediction" },
          text = "One bearer held in a light that keeps growing." },
        { name = "The Guardian", mods = { "Shared Light", "Chain Guidance", "Afterglow" },
          text = "The tank's star spills onto the group." },
        { name = "The Seeker", mods = { "Sheltering Light", "Seeking Light", "Parting Grace" },
          text = "Shields on the tank, and a star that finds the fallen." },
      },
    },
    { id = 39,
      name = "Rune of Elune's Guardian",
      role = "Ranged DPS (Druid, Balance)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_ElunesGuardian",
      keywords = "druid balance moonkin starfire wrath owl moon lunar arcane wrath moonfire hunters mark frostbolt " ..
          "arcane shot aimed shot steady shot prey sentinel",
      slots = { "Guardian", "Descent", "Blessing" },
      builtFrom = "Starfire",
      spentWith = "The owls dive on their own",
      resource = "Lunar owls, up to 3 waiting",
      core = "A Starfire that hits calls a lunar owl: 1 sec later it dives on the same enemy from the sky for 75% " ..
          "of that Starfire's damage, strikes up to 2 other enemies within 6 yards for 30% of that, and lays " ..
          "Moonlit Prey for 8 sec. Up to 3 wait at once; an owl whose target dies fades. Wrath: your Wrath on " ..
          "Moonlit Prey calls the owl back through it for 30% of your spell power " ..
          "as Nature damage. Moonfire: a dive on your Moonfire target extends it by 2 sec, up to 6 sec for each " ..
          "cast. Hunter's Mark: owls deal 20% more to your marked target, and the return strike also hits one other " ..
          "enemy within 8 yards for half.",
      loop = "Starfire; the owls dive on their own. Wrath their prey to call them back.",
      mods = {
        { name = "Moonpiercer",
          text = "Owls deal 20% more damage to their target: 90% of the Starfire's damage." },
        { name = "Silver Wings",
          text = "Each dive strikes up to 4 other enemies within 6 yards for 35% of its damage (instead of the " ..
              "core's 2 at 30%)." },
        { name = "Lunar Flock",
          text = "Each owl strikes 3 times, 1 sec apart, for 40% of its damage each (120% in all), each strike " ..
              "with the core's cleave, laying Moonlit Prey once. The last strike makes your next Starfire cost 20% " ..
              "less mana." },
        { name = "Sentinel of the Hunt",
          text = "With your Hunter's Mark on an enemy, Starfire calls a Sentinel instead: it strikes your marked " ..
              "target at once, after 3 sec and after 6 sec, for 45% of an owl's damage each, following your mark. " ..
              "Starfire while it hunts calls an owl as usual." },
        { name = "Frostfeather",
          text = "Half of each owl's dive is Frost damage, and 1 sec later it strikes again for 20% as Frost. A " ..
              "Frostbolt hit on an owl's target before it dives bursts for 25% of your spell power on it and up to " ..
              "2 other enemies within 6 yards, once for each owl." },
        { name = "Swift Judgment",
          text = "Owls dive 0.1 sec after Starfire instead of 1. Each dive makes your next Starfire cast 10% faster." },
        { name = "Patient Vigil",
          text = "Owls wait 3 sec, then dive for 20% more damage." },
        { name = "Lunar Guidance",
          text = "Owls deal 15% more damage to your Moonfire target and extend that Moonfire by 4 sec instead of 2, " ..
              "up to 8 sec for each cast." },
        { name = "Command the Hunt",
          text = "Your Arcane Shot or Aimed Shot on your Hunter's Mark target, while an owl or Sentinel is out, " ..
              "commands it to strike that target for 25% of your spell power, once every 6 sec." },
        { name = "Sun and Moon",
          text = "The return strike also deals 15% of your spell power as Nature damage to up to 4 other enemies " ..
              "within 6 yards." },
        { name = "Lunar Wound",
          text = "An owl's strike wounds its target for 60% of it again over 6 sec. A new wound keeps what is left " ..
              "of the last." },
        { name = "Guiding Wings",
          text = "Every third owl makes your next Starfire within 5 sec instant, and you move 20% faster for 5 sec." },
        { name = "Twilight Hunt",
          text = "Your Wrath on Moonlit Prey also calls an owl (for 65% of the Wrath's damage), and the return " ..
              "strike makes your next Wrath on that target within 5 sec deal 25% more." },
        { name = "Hunter's Pursuit",
          text = "An owl or Sentinel striking your Hunter's Mark target lays Exposed Prey (6 sec, once every 4 " ..
              "sec): your next Starfire on it deals 25% more, or your next Arcane Shot, Aimed Shot or Steady Shot " ..
              "on it deals 50% of your spell power more." },
        { name = "Elune's Chosen",
          text = "Every second owl dives twice, the second dive 0.5 sec after the first." },
      },
      builds = {
        { name = "The Hunter", mods = { "Moonpiercer", "Swift Judgment", "Lunar Wound" },
          text = "Quick owls, deep wounds." },
        { name = "The Flock", mods = { "Silver Wings", "Patient Vigil", "Guiding Wings" },
          text = "Big dives on packs, on the move." },
        { name = "The Watcher", mods = { "Lunar Flock", "Sun and Moon", "Twilight Hunt" },
          text = "Many strikes, and Wrath to follow." },
      },
    },
    { id = 40,
      name = "Rune of Astral Convergence",
      role = "Ranged DPS (Druid, Balance)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_AstralConvergence",
      keywords = "druid balance moonkin wrath starfire sun moon eclipse sunlight moonlight moonfire insect swarm " ..
          "lightning bolt flame shock splash aftershock eclipse",
      slots = { "Collision", "Alignment", "Flare" },
      builtFrom = "Wrath",
      spentWith = "Starfire, then Wrath",
      resource = "Sunlight and Moonlight, 5 enemies",
      core = "Wrath leaves Sunlight on its target for 18 sec. Starfire on it collides with it for 100% of your " ..
          "Arcane spell power, and for 90% of that on up to 4 other enemies within 8 yards, and leaves Moonlight " ..
          "for 18 sec. Your next Wrath on it flares for 40% of your Nature spell power, and for 75% of that on up " ..
          "to 4 other enemies within 8 yards, and leaves fresh Sunlight. Up to 5 enemies carry your marks. " ..
          "Moonfire: a collision on your Moonfire target also hits one other enemy within 8 yards for 40% of it. " ..
          "Insect Swarm: each flare on its target extends it by 2 sec, up to 6 sec per cast. Lightning Bolt: on " ..
          "Moonlight, it flares for 75% without leaving Sunlight, once every 6 sec per enemy.",
      loop = "Wrath, Starfire, Wrath on the same enemy: the last Wrath starts it again.",
      mods = {
        { name = "Perfect Alignment",
          text = "The collision deals 40% more damage: 140% of your Arcane spell power." },
        { name = "Converging Skies",
          text = "The collision's and the flare's splashes deal 30% more and reach 12 yards." },
        { name = "Astral Rupture",
          text = "Instead of a hit, the collision ruptures every enemy it strikes for 150% of its damage over 6 " ..
              "sec. A new rupture keeps what is left of the last; a flare on it deals its next tick at once." },
        { name = "Flame Eclipse",
          text = "A collision on your Flame Shock target also deals 45% of your Fire spell power as Fire damage to " ..
              "every enemy it strikes." },
        { name = "Lunar Aftershock",
          text = "2 sec after a collision, an aftershock strikes up to 5 enemies near its target for 30% of it." },
        { name = "Long Twilight",
          text = "Your marks last 22 sec instead of 18. Each second Sunlight was on its target adds 5% to the " ..
              "collision, up to 25%." },
        { name = "Crossed Horizons",
          text = "The collision's splash leaves Moonlight on the enemies it strikes for 6 sec; your flare's splash " ..
              "on a Moonlit enemy deals 80% more and spends it." },
        { name = "Steady Orbit",
          text = "Each flare makes your next Wrath or Starfire within 5 sec cast 40% faster." },
        { name = "Tidal Flare",
          text = "Lightning Bolt's flare deals 100% instead of 75% and leaves Sunlight." },
        { name = "Twin Moons",
          text = "A collision on your Moonfire target spreads that Moonfire, for what is left of it, to every enemy " ..
              "its splash strikes that lacks it." },
        { name = "Solar Return",
          text = "The flare deals 80% more damage: 72% of your Nature spell power." },
        { name = "Lunar Dominance",
          text = "Each flare makes your next Starfire within 5 sec cast 50% faster and cost 20% less mana." },
        { name = "Eventide",
          text = "Each flare leaves a field 6 yards wide for 4 sec: every second, 12% of your Arcane spell power " ..
              "to up to 5 enemies in it. Fields overlap." },
        { name = "Insect Renewal",
          text = "Flares on your Insect Swarm target deal 40% more, and spread that Insect Swarm, for what is left " ..
              "of it, to up to 4 enemies within 8 yards that lack it." },
        { name = "Total Eclipse",
          text = "Every third flare also collides on its target (the splash included), without spending or " ..
              "leaving marks." },
      },
      builds = {
        { name = "The Eclipse", mods = { "Perfect Alignment", "Long Twilight", "Solar Return" },
          text = "Patient, heavy hits." },
        { name = "The Constellation", mods = { "Converging Skies", "Crossed Horizons", "Lunar Dominance" },
          text = "Marks across the pack." },
        { name = "The Wanderer", mods = { "Astral Rupture", "Steady Orbit", "Eventide" },
          text = "Burns and fields, on the move." },
        { name = "The Swarm", mods = { "Astral Rupture", "Twin Moons", "Insect Renewal" },
          text = "Moonfire and Insect Swarm kept alive." },
      },
    },
    { id = 41,
      name = "Rune of Ursoc's Champion",
      role = "Tank (Druid, Guardian)",
      roles = { "TANK" },
      icon = "Ability_Rune_UrsocsChampion",
      keywords = "druid guardian bear tank barkskin maul shield absorb ursoc mangle swipe earth shock earth shield " ..
          "thunder clap regrowth rejuvenation impact",
      slots = { "Impact", "Guard", "Resolve" },
      builtFrom = "Barkskin, in Bear Form",
      spentWith = "Maul",
      resource = "Ursoc's Guard, 16 sec",
      core = "Barkskin in Bear Form also raises Ursoc's Guard for 16 sec, an absorb of 16% of your maximum health, " ..
          "and comes back 30 sec sooner. Each main-hand swing in Bear Form, Maul or not, brings Barkskin back 3 " ..
          "sec sooner. Swipe in the guard adds 3% of your maximum health to it, once. Maul in the guard releases " ..
          "the impact in a 10-yard cone in front of you (up to 3 enemies): 75% of your attack power plus all the " ..
          "guard has absorbed so far (that part at most 40% of your maximum health). The guard stays up after the " ..
          "impact and keeps absorbing until it is used up or runs out; one impact a guard. Leaving Bear Form ends " ..
          "the guard. Mangle marks its target for 6 sec: it deals you 5% less damage, and the impact there also " ..
          "deals 20% of your attack power to up to 4 enemies near it, with threat. Earth Shock (which you can cast " ..
          "in Bear Form): your next impact deals 15% more, half of it as Nature damage.",
      loop = "Barkskin in Bear Form, Mangle and Swipe, then Maul for the impact; the guard soaks on.",
      mods = {
        { name = "Crushing Champion",
          text = "The impact deals 30% more damage." },
        { name = "Packbreaker",
          text = "The impact strikes up to 6 enemies instead of 3." },
        { name = "Unbroken Champion",
          text = "The impact comes when the guard is used up or runs out instead of with Maul, for 125% of its " ..
              "damage (it counts all the guard absorbed)." },
        { name = "Stoneguard",
          text = "Your Earth Shield healing you during the guard makes the impact deal 20% more. No extra charge is " ..
              "used." },
        { name = "Thunderbear",
          text = "Thunder Clap during the guard makes the impact also deal 20% of your attack power as Nature " ..
              "damage to each enemy it hits." },
        { name = "Rolling Guard",
          text = "Every Swipe in the guard adds its 3% of your maximum health, up to 3 times a guard." },
        { name = "Earthen Hide",
          text = "The guard absorbs 20% more." },
        { name = "Ursoc's Challenge",
          text = "Mangle's mark has its target deal you 11% less instead of 5%." },
        { name = "Rending Maul",
          text = "The impact on your Mangle target makes it bleed for 30% of the impact's damage over 6 sec." },
        { name = "Earthshock Roar",
          text = "Earth Shock in the guard adds 4% of your maximum health to it, once a guard." },
        { name = "Defiant Roar",
          text = "The impact generates 50% more threat." },
        { name = "Restoring Force",
          text = "The impact heals you for 20% of its damage, up to 3% of your maximum health." },
        { name = "Bear's Momentum",
          text = "After the impact, your next Maul within 6 sec deals 20% more damage." },
        { name = "Lifebloom Hide",
          text = "The impact while your Regrowth is on you heals you for 60% of your spell power, up to 6% of your " ..
              "maximum health." },
        { name = "Shielding Roots",
          text = "Barkskin while your Rejuvenation is on you also shields you for 6% of your maximum health for 4 " ..
              "sec." },
      },
      builds = {
        { name = "The Bulwark", mods = { "Packbreaker", "Earthen Hide", "Defiant Roar" },
          text = "Hold the pack and hold the line." },
        { name = "The Breaker", mods = { "Crushing Champion", "Rolling Guard", "Bear's Momentum" },
          text = "Soak, then crush." },
        { name = "The Stoneheart", mods = { "Unbroken Champion", "Ursoc's Challenge", "Restoring Force" },
          text = "Let the guard break on its own." },
      },
    },
    { id = 42,
      name = "Rune of the Duelist",
      role = "Melee DPS (Rogue, Combat)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_Duelist",
      keywords = "rogue combat sinister strike sabre slash pistol shot broadside gun explosion combo point energy " ..
          "eviscerate fire blast lightning shield hunters mark icy touch renew arcane shot powder",
      slots = { "Pistol", "Powder", "Footwork" },
      builtFrom = "Sabre Slash (Sinister Strike)",
      spentWith = "Pistol Shot (Arcane Shot) and Broadside (Rapid Fire)",
      resource = "Opening Shot, one held",
      core = "Sinister Strike becomes Sabre Slash: its damage and combo point, a sabre's look. Every third Sabre " ..
          "Slash that hits readies Opening Shot for 8 sec (one held), for Pistol Shot: 10 Energy, 6 sec cooldown, " ..
          "an enemy within 20 yards, 110% of your attack power as Physical damage and 1 combo point. After a Pistol " ..
          "Shot, your next Sabre Slash within 6 sec deals 15% more and also strikes one enemy nearby for 40%. " ..
          "Eviscerate while Opening Shot is ready makes your next Pistol Shot deal 10% more for each combo point " ..
          "(50% at most). Fire Blast: a hit makes your next Pistol Shot within 8 sec explode for 20% of your attack " ..
          "power plus 20% of your spell power as Fire on up to 3 enemies. Broadside, a finishing move (35 Energy, " ..
          "12 sec cooldown): three pistol blasts, each 45% of your attack power plus 7% per combo point, to its " ..
          "target and up to 7 enemies within 8 yards. Arcane Shot becomes Pistol Shot and Rapid Fire becomes " ..
          "Broadside: each is yours only while you know the ability it replaces. The pistol is conjured.",
      loop = "Sabre Slash three times, Pistol Shot; Eviscerate first for a bigger shot.",
      mods = {
        { name = "Heavy Caliber",
          text = "Pistol Shot deals 40% more damage." },
        { name = "Gunslinger",
          text = "Pistol Shot fires twice, 65% of its damage each; only the first grants a combo point." },
        { name = "Scattershot",
          text = "Pistol Shot spreads in a cone: up to 3 other enemies in front of you, as far as 10 yards past its " ..
              "target, take half its damage." },
        { name = "Flame Pistol",
          text = "Fire Blast's powder explosion deals 35% more damage and hits up to 5 enemies." },
        { name = "Storm Pistol",
          text = "Pistol Shot while your Lightning Shield is up also deals 25% of your spell power as Nature damage " ..
              "to its target." },
        { name = "Powder and Steel",
          text = "The Sabre Slash after a Pistol Shot deals 30% more instead of 15%." },
        { name = "Between the Eyes",
          text = "Eviscerate while Opening Shot is ready makes your next Pistol Shot deal 15% more for each combo " ..
              "point instead of 10% (75% at most)." },
        { name = "Loaded Powder",
          text = "Fire Blast's powder explosion deals 25% more damage and hits up to 5 enemies." },
        { name = "Marked Shot",
          text = "Pistol Shot on your Hunter's Mark target makes your next Sabre Slash within 6 sec deal 25% more " ..
              "damage." },
        { name = "Frozen Powder",
          text = "Pistol Shot on your Frost Fever target bursts for 20% of your attack power as Frost damage on up " ..
              "to 3 enemies within 6 yards, once every 8 sec." },
        { name = "Quick Draw",
          text = "Every second Sabre Slash readies Opening Shot instead of every third." },
        { name = "Cut and Run",
          text = "Pistol Shot makes you move 25% faster for 4 sec." },
        { name = "Efficient Duelist",
          text = "Pistol Shot gives its 10 Energy back when it hits, once every 6 sec." },
        { name = "Healing Powder",
          text = "Pistol Shot while your Renew is on you heals you for 30% of your spell power, once every 10 sec." },
        { name = "Arcane Powder",
          text = "Pistol Shot makes your next Pistol Shot within 12 sec deal 25% more damage." },
      },
      builds = {
        { name = "The Gunslinger", mods = { "Gunslinger", "Powder and Steel", "Quick Draw" },
          text = "Shot, slash, shot again." },
        { name = "The Executioner", mods = { "Heavy Caliber", "Between the Eyes", "Efficient Duelist" },
          text = "Eviscerate, then one big shot." },
        { name = "The Scatterer", mods = { "Scattershot", "Loaded Powder", "Cut and Run" },
          text = "Powder and lead over the pack." },
      },
    },
    { id = 43,
      name = "Rune of the Stormreaver",
      role = "Melee DPS (Shaman, Enhancement)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_Stormreaver",
      keywords = "shaman enhancement stormstrike lava lash lightning shield storm thunder nature melee flame shock " ..
          "windfury maelstrom weapon thunderbomb magma breaker reset",
      slots = { "Stormstrike", "Lava Lash", "Storm" },
      builtFrom = "Stormstrike (and your swings)",
      spentWith = "Lava Lash",
      resource = "Molten Charge, 8 sec; resets",
      core = "Stormbringer: your melee swings (Windfury's too) have a 20% chance to reset Stormstrike and make your " ..
          "next one free. Molten Charge: Stormstrike makes your next Lava Lash within 8 sec deal 40% more, and each " ..
          "tick of your Flame Shock has a 25% chance to reset Lava Lash (at most once every 1.5 sec). Eruption: " ..
          "Lava Lash on an enemy you Stormstruck in the last 8 sec deals 55% of your attack power as Nature damage " ..
          "to every enemy within 8 yards of it. Your melee abilities discharge Lightning Shield at their target, " ..
          "once a second: its own damage, a third of your spell power and 10% of your attack power, and the shield " ..
          "keeps its charges.",
      loop = "Stormstrike, then Lava Lash on the same enemy; swing and let Flame Shock tick to reset them.",
      mods = {
        { name = "Thunderbomb",
          text = "Stormstrike becomes Thunderbomb: a bomb thrown at an enemy up to 20 yards away that bursts after " ..
              "1 sec for 65% of your weapon damage as Nature damage to every enemy within 8 yards. Stormbringer " ..
              "resets it." },
        { name = "Static Strikes",
          text = "Stormstrike spends up to 3 of your Lightning Shield charges (never the last), each a discharge at " ..
              "its target." },
        { name = "Eye of the Tempest",
          text = "Stormstrike deals 100% more damage when no other enemy is within 8 yards of its target." },
        { name = "Echoing Strike",
          text = "Stormstrike strikes its target twice more over 2 sec, each for 40% of its damage as Nature " ..
              "damage." },
        { name = "Overcharge",
          text = "Stormbringer's chance is 45% instead of 20%." },
        { name = "Magma Breaker",
          text = "Lava Lash becomes Magma Breaker: 35% of your weapon damage as Fire damage to up to 8 enemies in " ..
              "a 10 yard cone before you, spreading your Flame Shock to every one of them." },
        { name = "Molten Spread",
          text = "Lava Lash spreads your Flame Shock from its target to up to 4 enemies within 8 yards." },
        { name = "White-Hot",
          text = "Lava Lash burns its target for 40% of your attack power as Fire damage over 6 sec, and each " ..
              "other enemy its Eruption hits for a quarter of that. A new burn keeps what is left of the last." },
        { name = "Hot Hand",
          text = "Flame Shock resets Lava Lash 60% of the time instead of 25%, and a reset Lava Lash deals 60% " ..
              "more." },
        { name = "Cinder Echo",
          text = "Lava Lash deals 100% of your last Stormstrike's damage again as Fire damage, and 40% of that to " ..
              "each other enemy its Eruption hits." },
        { name = "Stormfront",
          text = "Stormstrike and Lava Lash raise the Stormfront around you for 16 sec: every 2 sec, 8% of your " ..
              "attack power as Nature damage to up to 5 enemies within 8 yards." },
        { name = "Tempo",
          text = "Alternating Stormstrike and Lava Lash gives you a stack of Tempo: 4% more damage each, up to 5, " ..
              "for 10 sec." },
        { name = "Ride the Lightning",
          text = "Each reset of Stormstrike or Lava Lash gives you 40% melee haste for 6 sec." },
        { name = "Maelstrom",
          text = "Each reset of Stormstrike or Lava Lash gives you 3 stacks of Maelstrom Weapon." },
        { name = "Violent Grounding",
          text = "Each of the rune's discharges also strikes up to 3 other enemies within 8 yards of its target for " ..
              "half its damage." },
      },
      builds = {
        { name = "The Bombardier", mods = { "Thunderbomb", "Magma Breaker", "Stormfront" },
          text = "Bombs and cones on the pack." },
        { name = "The Duelist", mods = { "Eye of the Tempest", "Cinder Echo", "Tempo" },
          text = "One enemy, both hands." },
        { name = "The Maelstrom", mods = { "Overcharge", "Hot Hand", "Maelstrom" },
          text = "Resets feeding your spells." },
      },
    },
    { id = 44,
      name = "Rune of Ember's Wrath",
      role = "Melee DPS (Druid, Feral)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_EmbersWrath",
      keywords = "druid feral cat form fire blast rake rip ferocious bite swipe mangle cinder wound burn bleed fire " ..
          "mage energy flame shock claw blazing strike fiery explosion shaman shred ferocious bite flame shock icy " ..
          "touch pyroblast swipe rejuvenation rake spread",
      slots = { "Ignition", "Claws", "Instinct" },
      builtFrom = "Rake or Rip",
      spentWith = "Fire Blast, in Cat Form too",
      resource = "Cinder Wound, 6 sec",
      core = "Your Fire Blast works in Cat Form, at its own mana cost and cooldown. On an enemy bleeding from your " ..
          "own Rake or Rip it ignites Cinder Wound: 70% of your attack power plus 100% of your spell power as Fire " ..
          "damage over 6 sec, a tick every 2 sec. The bleed stays; a new wound keeps what is left of the last, up " ..
          "to twice a fresh one. Shred on your Cinder Wound adds 10% of your attack power as Fire, once every 3 sec " ..
          "for each enemy. Ferocious Bite on it makes it last 1 sec longer for each combo point (5 sec for each " ..
          "wound). Flame Shock: Fire Blast on your Flame Shock target with your Cinder Wound spreads the wound to " ..
          "one more enemy within 8 yards, once every 8 sec. Flame Shock (in Cat Form too) kindles your next Claw or " ..
          "Swipe within 10 sec: Claw becomes Blazing Strike, its hit again on a second enemy within 5 yards and " ..
          "both bleeding for 60% of your attack power over 6 sec; Swipe becomes Fiery Explosion, 55% of your " ..
          "attack power as Fire damage to up to 8 enemies within 8 yards, each left with a whole Cinder Wound.",
      loop = "Rake or Rip, Fire Blast to ignite, Shred and Bite to feed it; Flame Shock, then Claw or Swipe.",
      spells = {
        ["Fire Blast"] = "Usable in Cat Form. On an enemy bleeding from your own Rake or Rip, ignites Cinder " ..
            "Wound: 70% of your attack power plus 100% of your spell power as Fire damage over 6 sec.",
        ["Flame Shock"] = "Usable in Cat Form. Kindles your next Claw or Swipe within 10 sec: Claw becomes " ..
            "Blazing Strike, Swipe becomes Fiery Explosion.",
        ["Claw"] = "Kindled (after Flame Shock): becomes Blazing Strike, its hit again on a second enemy within 5 " ..
            "yards, and both bleed for 60% of your attack power over 6 sec. Fire Blast ignites that bleed too.",
        ["Swipe (Cat)"] = "Kindled (after Flame Shock): becomes Fiery Explosion, 55% of your attack power as " ..
            "Fire damage to up to 8 enemies within 8 yards, each left with a whole Cinder Wound.",
        ["Rake"] = "Your bleed lets Fire Blast ignite Cinder Wound on this enemy.",
        ["Rip"] = "Your bleed lets Fire Blast ignite Cinder Wound on this enemy.",
      },
      mods = {
        { name = "Cinderclaw",
          text = "Cinder Wound deals 30% more damage." },
        { name = "Wildfire Claws",
          text = "Blazing Strike hits up to 2 other enemies within 5 yards for half its damage; with none near, its " ..
              "target takes 25% more." },
        { name = "Living Flame",
          text = "Cinder Wound deals 15% more damage." },
        { name = "Flame Shock Claws",
          text = "Blazing Strike on your Flame Shock target deals 25% more as Fire damage." },
        { name = "Frozen Embers",
          text = "Fire Blast on your Frost Fever target also deals 20% of your attack power as Frost damage, once " ..
              "every 6 sec." },
        { name = "Ember Rush",
          text = "Fire Blast makes you move 20% faster for 4 sec, and your next Shred within 6 sec gives 10 Energy " ..
              "back." },
        { name = "Smoldering Bite",
          text = "Ferocious Bite on your Cinder Wound deals its next tick at once, without adding a tick." },
        { name = "Firestorm Pounce",
          text = "Flame Shock's spread reaches 3 enemies instead of 1." },
        { name = "Phoenix Claws",
          text = "Pyroblast on your Cinder Wound target bursts for 40% of your spell power as Fire damage, once " ..
              "every 8 sec." },
        { name = "Wildfire Swipe",
          text = "Swipe spreads half of what is left of a Cinder Wound in its reach to one more enemy within 8 " ..
              "yards, once every 8 sec." },
        { name = "Ashen Renewal",
          text = "Igniting a Cinder Wound gives you 10 Energy, once every 8 sec." },
        { name = "Flame-Tipped Claws",
          text = "Blazing Strike deals 40% more damage to its target, as Fire." },
        { name = "Phoenix Scar",
          text = "When a Cinder Wound runs out, it deals 20% of your attack power as Fire damage to its target." },
        { name = "Healing Flame",
          text = "Fire Blast on a bleeding enemy while your Rejuvenation is on you heals you for 2% of your maximum " ..
              "health, once every 10 sec." },
        { name = "Burning Rake",
          text = "Rake on your Cinder Wound target makes your next Blazing Strike within 6 sec deal 30% more " ..
              "damage." },
      },
      builds = {
        { name = "The Pyre", mods = { "Cinderclaw", "Smoldering Bite", "Phoenix Scar" },
          text = "One deep wound, fed and burst." },
        { name = "The Wildfire", mods = { "Wildfire Claws", "Firestorm Pounce", "Flame-Tipped Claws" },
          text = "Flame Shock and claws through the pack." },
        { name = "The Ember", mods = { "Living Flame", "Ember Rush", "Ashen Renewal" },
          text = "Fast and fed with Energy." },
      },
    },
    { id = 45,
      name = "Rune of Whitefang",
      role = "Melee DPS (Druid, Feral)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_Whitefang",
      keywords = "druid feral cat form icy touch shred mangle ferocious bite frost frozen prey shatter death knight " ..
          "energy frost shock claw frostfang glacial burst shaman rake ferocious bite frostbolt lightning shield " ..
          "flame shock hunters mark moonfire rejuvenation",
      slots = { "Shatter", "Hunt", "Instinct" },
      builtFrom = "Icy Touch, in Cat Form too",
      spentWith = "Shred or Mangle",
      resource = "Frozen Prey, 16 sec",
      core = "Your Icy Touch, in Cat Form or not (its Frost rune, damage and Frost Fever as ever), lays Frozen Prey " ..
          "on the enemy for 16 sec; your next Shred or Mangle on it shatters it for 200% of your attack power as " ..
          "Frost damage. One mark at a time, one shatter a strike. With your Rake on it, the shatter also leaves " ..
          "Frozen Wound: 25% of your attack power as Frost damage over 6 sec; Ferocious Bite on Frozen Wound deals " ..
          "its next tick at once. Frostbolt: a hit on Frozen Prey makes its shatter deal 15% more and the mark last " ..
          "2 sec longer, once for each mark. Frost Shock (in Cat Form too) chills your next Claw within 10 sec: it " ..
          "becomes Frostfang Strike, its hit again on a second enemy within 5 yards and both frostbitten for 100% " ..
          "of your attack power over 6 sec and 30% slower.",
      loop = "Icy Touch, Rake, then Shred or Mangle to shatter; Bite the wound.",
      spells = {
        ["Icy Touch"] = "Usable in Cat Form. Lays Frozen Prey on the enemy for 16 sec; your next Shred or Mangle " ..
            "on it shatters it for 200% of your attack power as Frost damage.",
        ["Frost Shock"] = "Usable in Cat Form. Chills your next Claw within 10 sec: it becomes Frostfang Strike " ..
            "(with Glacial Burst, your next Swipe becomes Glacial Burst).",
        ["Claw"] = "Frostbitten (after Frost Shock): becomes Frostfang Strike, its hit again on a second enemy " ..
            "within 5 yards, and both frostbitten for 100% of your attack power over 6 sec and 30% slower.",
        ["Swipe (Cat)"] = "With Glacial Burst, frostbitten (after Frost Shock): becomes Glacial Burst, 100% of " ..
            "your attack power as Frost damage to up to 8 enemies within 8 yards, each slowed 50% for 4 sec.",
        ["Shred"] = "Shatters your Frozen Prey on this enemy for 200% of your attack power as Frost damage.",
        ["Mangle (Cat)"] = "Shatters your Frozen Prey on this enemy for 200% of your attack power as Frost damage.",
      },
      mods = {
        { name = "Predator's Fang",
          text = "The shatter deals 15% more damage." },
        { name = "Killing Frost",
          text = "The shatter deals 45% more to an enemy below 35% health." },
        { name = "Glacial Claws",
          text = "The shatter also hits up to 3 other enemies within 8 yards for 40% of its damage." },
        { name = "Stormfang",
          text = "The shatter while your Lightning Shield is up also deals 20% of your spell power as Nature " ..
              "damage." },
        { name = "Flamefang",
          text = "The shatter on your Flame Shock target also deals 20% of your spell power as Fire damage." },
        { name = "Frozen Wound",
          text = "Frozen Wound deals 100% more damage." },
        { name = "Cold Blood",
          text = "Ferocious Bite on your Frozen Wound also deals 20% of your attack power as Frost damage for each " ..
              "combo point." },
        { name = "Predator's Chill",
          text = "Frostbolt's empowering makes the shatter deal 20% more instead of 15%." },
        { name = "Marked Prey",
          text = "The shatter on your Hunter's Mark target also hits one other enemy within 8 yards for half its " ..
              "damage." },
        { name = "Moonfrost",
          text = "The shatter on your Moonfire target extends that Moonfire by 2 sec, up to 6 sec for each cast." },
        { name = "Glacial Burst",
          text = "Frost Shock also chills your next Swipe: it becomes Glacial Burst, 100% of your attack power as " ..
              "Frost damage to up to 8 enemies within 8 yards, each slowed 50% for 4 sec. It does not shatter." },
        { name = "Winter's Recovery",
          text = "Shattering gives you 8 Energy, once every 9 sec." },
        { name = "Lingering Frost",
          text = "Shattering slows the enemy by 30% for 3 sec, and your next Shred deals 30% more damage." },
        { name = "Mending Fang",
          text = "Shattering while your Rejuvenation is on you heals you for 2% of your maximum health, once every " ..
              "10 sec." },
        { name = "Clawing Cold",
          text = "Shattering a mark your Frostbolt empowered makes your next Shred within 6 sec cost 5 less " ..
              "Energy." },
      },
      builds = {
        { name = "The Fang", mods = { "Predator's Fang", "Frozen Wound", "Winter's Recovery" },
          text = "One deep bite and a wound." },
        { name = "The Pack", mods = { "Glacial Claws", "Marked Prey", "Glacial Burst" },
          text = "Shatter through a pack." },
        { name = "The Frostcaller", mods = { "Stormfang", "Predator's Chill", "Clawing Cold" },
          text = "Frostbolt the prey, then shatter it." },
      },
    },
    { id = 46,
      name = "Rune of Red Communion",
      role = "Tank (Death Knight, Blood; Warlock, Affliction)",
      roles = { "TANK" },
      icon = "Ability_Rune_RedCommunion",
      keywords = "death knight blood boil blood strike link tether crimson communion sanguine recall absorb shadow " ..
          "warlock affliction tank heal corruption mangle rend earth shield death coil holy shock",
      slots = { "Communion", "Reclamation", "Recall" },
      builtFrom = "Blood Boil (Crimson Communion)",
      spentWith = "Blood Strike and Sanguine Recall (Death Strike)",
      resource = "Crimson Links, 5 at once",
      core = "Blood Boil becomes Crimson Communion (20 Rage, 6 sec cooldown, no rune): as ever, and it links up to " ..
          "5 enemies it hits to you for 10 sec (your selected enemy first, then the nearest). Blood Reclamation: " ..
          "7.5% of all the damage you deal to linked enemies heals you, gathered and healed once a second (at most " ..
          "3% of your maximum health a second). Your Blood Strike on a linked enemy also deals 55% of your attack " ..
          "power as Shadow damage to it (Crimson Strike) and pulses 30% of your attack power as Shadow damage to " ..
          "each other link within 20 yards, once every 2 sec. Death Strike becomes Sanguine Recall (18 sec, free, " ..
          "off the global cooldown): each link within 20 yards takes 30% of your attack power as Shadow damage, and " ..
          "you gain an absorb of 3% of your maximum health plus 0.5% for each further link (5% at most) for 5 sec. " ..
          "As every Tank Collection rune: NPC attacks never critically strike you, and your taunt (Taunt, Growl, " ..
          "Dark Command or Righteous Defense) becomes Challenge (free, 30 yards, 8 sec). Corruption: Blood Strike " ..
          "on a linked enemy with your Corruption makes it last 1 sec longer (up to 4 sec for each cast), once " ..
          "every 2 sec.",
      loop = "Blood Boil to link the pull; Blood Strike a linked enemy; Sanguine Recall before a big hit.",
      spells = {
        ["Death Strike"] = "Becomes Sanguine Recall.",
        ["Blood Boil"] = "Crimson Communion: links up to 5 enemies it hits to you for 10 sec. Costs 20 Rage and " ..
            "has a 6 sec cooldown instead of its Blood rune.",
        ["Blood Strike"] = "On a linked enemy: Crimson Strike, 55% of your attack power as Shadow damage, and a " ..
            "pulse of 30% of your attack power as Shadow damage to the other links, once every 2 sec.",
      },
      mods = {
        { name = "Sovereign Bond",
          text = "Your selected linked enemy deals 5% less damage to you while within 20 yards." },
        { name = "Bloodbound Court",
          text = "Up to 8 enemies are linked, and the rune's own strikes on links deal 12% more." },
        { name = "Long Veins",
          text = "Links last 15 sec and reach 30 yards, and Crimson Strike deals 80% of your attack power." },
        { name = "Corrupt Communion",
          text = "Crimson Communion also lays your Corruption on a linked enemy, once every 18 sec." },
        { name = "Thorned Communion",
          text = "Mangle on a linked enemy also strikes and pulses, as Blood Strike does (sharing its 2 sec)." },
        { name = "Crimson Feast",
          text = "Blood Reclamation heals 9% of the damage." },
        { name = "Arterial Echo",
          text = "Blood Strike also leaves 35% of your attack power as Shadow damage over 4 sec on its linked " ..
              "victim. A refresh keeps what is unpaid." },
        { name = "Shared Weakness",
          text = "Communion pulses make their enemies deal 8% less magic damage to you for 4 sec." },
        { name = "Rending Communion",
          text = "A Blood Strike on your Rend target also deals 25% of your attack power as Physical damage." },
        { name = "Earthbound Blood",
          text = "Blood Strike on a link while your Earth Shield is on you also shields you for 1% of your maximum " ..
              "health for 4 sec, once every 6 sec." },
        { name = "Coagulated Throne",
          text = "Sanguine Recall's absorb starts at 5% of your maximum health, 7% at most." },
        { name = "Rapid Recall",
          text = "Sanguine Recall's cooldown is 14 sec." },
        { name = "Blood for Blood",
          text = "Sanguine Recall also heals you for 2% of your maximum health and deals 45% of your attack " ..
              "power to each link." },
        { name = "Death's Recall",
          text = "Death Coil on a linked enemy brings Sanguine Recall back 2 sec sooner, once every 8 sec." },
        { name = "Holy Communion",
          text = "Holy Shock healing you while you have a link shields you for 2% of your maximum health for 4 sec, " ..
              "once every 10 sec." },
      },
      builds = {
        { name = "Boss Anchor", mods = { "Sovereign Bond", "Crimson Feast", "Coagulated Throne" },
          text = "One enemy held, steady recovery, a large shield." },
        { name = "Distributed Suppression", mods = { "Bloodbound Court", "Shared Weakness", "Rapid Recall" },
          text = "More links, magic suppressed, frequent recalls." },
        { name = "Mobile Recovery", mods = { "Long Veins", "Arterial Echo", "Blood for Blood" },
          text = "Long links, damage over time, healing on Recall." },
      },
    },
    { id = 47,
      name = "Rune of the Primal Worldwarden",
      role = "Tank (Shaman, Enhancement; Druid, Guardian)",
      roles = { "TANK" },
      icon = "Ability_Rune_PrimalWorldwarden",
      keywords = "shaman enhancement earth shock flame shock frost shock stormstrike lava lash magma totem " ..
          "worldheart shield druid guardian tank blood strike judgment consecration earth shield thunder clap death " ..
          "coil",
      slots = { "Shockcraft", "Worldheart", "Enhancement" },
      builtFrom = "Earth, Flame or Frost Shock",
      spentWith = "Stormstrike and Lava Lash (Magma Lash)",
      resource = "The Worldheart Totem's last command, 10 sec",
      core = "Stoneskin Totem becomes Worldheart Totem (6 sec): a totem follows 4 yards behind you for 30 min. With " ..
          "a shield on, it gives you Worldguard: 8% less damage taken and 200% more threat. Your Shocks command it: " ..
          "Frost Shock a Frost hold on up to 8 enemies within 10 yards of it for 12 sec: they are slowed by 35% and " ..
          "deal you 6% less damage, plus 1% for each enemy held (6% more at most); Earth Shock an absorb of 3% of " ..
          "your maximum health for 4 sec; Flame Shock 40% of your attack power as Fire damage to up to 5 enemies " ..
          "within 8 yards of it. Play Frost Shock and the other Shock in turn: the hold outlasts the Shock's " ..
          "cooldown. Stormstrike repeats your last command at 60%, once every 6 sec. Lava Lash becomes Magma Lash: " ..
          "a magma line from you to the totem for 4 sec, 20% of your attack power as " ..
          "Fire damage each second to up to 5 enemies on it. Totemic Recall becomes Place Worldheart (8 sec), which " ..
          "anchors the totem at your target within 20 yards for 6 sec. NPC attacks never critically strike you, and " ..
          "your taunt becomes Challenge (free, 30 yards, 8 sec).",
      loop = "Worldheart Totem and a shield; Frost Shock to hold the pack, the other Shock between; Stormstrike " ..
          "to repeat it.",
      spells = {
        ["Stoneskin Totem"] = "Becomes Worldheart Totem.",
        ["Totemic Recall"] = "Becomes Place Worldheart.",
        ["Earth Shock"] = "Commands the Worldheart: an absorb of 3% of your maximum health for 4 sec.",
        ["Flame Shock"] = "Commands the Worldheart: 40% of your attack power as Fire damage to up to 5 enemies " ..
            "within 8 yards of it.",
        ["Frost Shock"] = "Commands the Worldheart: up to 8 enemies within 10 yards of it slowed 35% and dealing " ..
            "you 6% less damage, plus 1% for each enemy held (6% more at most), for 12 sec.",
        ["Stormstrike"] = "Repeats your last Shock command at 60% strength, once every 6 sec.",
        ["Lava Lash"] = "Magma Lash (with the Worldheart out): a magma line from you to the totem for 4 sec.",
      },
      mods = {
        { name = "Earthen Command",
          text = "Earth Shock's command absorbs 5% of your maximum health; its echo 3%." },
        { name = "Flame Dominion",
          text = "Flame's command deals 60% of your attack power and heals you for 2% of your maximum health plus " ..
              "0.5% for each enemy it burns; its echo 60% of that." },
        { name = "Winter Command",
          text = "The Frost hold starts at 9% instead of 6% (its echo 60% of it), and slows by 45%." },
        { name = "Bloodstone Command",
          text = "Blood Strike within 6 sec of an Earth command shields you for 2% of your maximum health for 4 " ..
              "sec, once for each command." },
        { name = "Judgment of the Elements",
          text = "Judgment repeats your last Shock command (within 10 sec) at half strength, once every 8 sec." },
        { name = "Deepstone Heart",
          text = "Worldguard reduces damage taken by 11%. A shield is still needed." },
        { name = "Wide Communion",
          text = "Commands reach 12 yards (Flame up to 8 enemies), and the Frost hold grows 1.6% for each enemy " ..
              "held instead of 1% (9.6% more at most)." },
        { name = "Striding Heart",
          text = "Place Worldheart's cooldown is 5 sec, and placing it makes you move 25% faster for 3 sec: " ..
              "enemies in your Frost hold deal you 10% less meanwhile." },
        { name = "Consecrated Heart",
          text = "Standing in your Consecration with Worldguard up shields you for 2% of your maximum health for 4 " ..
              "sec, once every 8 sec." },
        { name = "Earthen Communion",
          text = "Your Earth Shield healing you with Worldguard up makes your next Shock command within 6 sec 20% " ..
              "stronger, once every 8 sec." },
        { name = "Resonant Strikes",
          text = "Lava Lash also repeats your last Shock command at 60% strength, and an echo can come every 4 sec." },
        { name = "Molten Causeway",
          text = "Magma Lash's line deals 30% of your attack power a tick and is 5 yards wide." },
        { name = "Stoneblood Lash",
          text = "Lava Lash also heals you for 1.5% of your maximum health, once every 4 sec." },
        { name = "Thunderheart",
          text = "Thunder Clap repeats your last Shock command (within 10 sec) at half strength, once every 8 sec." },
        { name = "Runic Renewal",
          text = "Death Coil with Worldguard up heals you for 30% of your spell power, at most 2% of your maximum " ..
              "health, once every 8 sec." },
      },
      builds = {
        { name = "Earth Bulwark", mods = { "Earthen Command", "Deepstone Heart", "Resonant Strikes" },
          text = "Reliable absorbs, constant mitigation, frequent Earth echoes." },
        { name = "Elemental Pack", mods = { "Flame Dominion", "Wide Communion", "Molten Causeway" },
          text = "Large Fire bursts and wider fissures." },
        { name = "Winter Pursuit", mods = { "Winter Command", "Striding Heart", "Stoneblood Lash" },
          text = "Enemies held back, a quick totem, melee healing." },
      },
    },
    { id = 48,
      name = "Rune of the Black Covenant",
      role = "Tank (Warlock; Death Knight, Blood)",
      roles = { "TANK" },
      icon = "Ability_Rune_BlackCovenant",
      keywords = "warlock voidwalker searing pain drain life covenant armor bind voidwalker shadowflame soul siphon " ..
          "intercession curse of weakness curse of tongues demon tank blood strike earth shield corruption icy " ..
          "touch frost fever judgment blood boil",
      slots = { "Covenant Armor", "Siphon", "Intercession" },
      builtFrom = "Bind: Voidwalker (in Summon Voidwalker's place)",
      spentWith = "Covenant Lash, Soul Siphon and Dark Intercession",
      resource = "Covenant Armor, until unbound",
      core = "Summon Voidwalker becomes Bind: Voidwalker (2 sec cast, 10 sec): a Voidwalker binds to you as " ..
          "Covenant Armor until you cast it again: 50% more armor plus 2,500 armor at level 60 (added to your " ..
          "other armor bonuses, never multiplying them), 15% more maximum health, 200% more threat, and a " ..
          "Voidwalker's purple shadow about you. Armor past the cap: each 1,000 armor beyond what reaches the 75% " ..
          "cap makes physical damage taken 0.8% lower (10% at most). While bound, Searing Pain becomes Covenant " ..
          "Lash (instant, 10 yards, 8% of base mana: 80% of your spell power as Shadowflame damage, 100% more " ..
          "threat) and, if you know Drain Life, Drain Life becomes Soul Siphon (a 3 sec channel at 70% speed, 6% " ..
          "of base mana, 15 sec cooldown: each second 45% of your spell power as Shadow damage and 1.25% of your " ..
          "maximum health back). Its victim is Hollowed for 15 sec: it deals you 16% less damage. Shadow Ward " ..
          "becomes Dark Intercession (30 sec): 15% less damage taken for 6 sec, Covenant Lash meanwhile also " ..
          "hitting up to 4 enemies within 6 yards for 50%. Your Curse of Weakness has its victim deal 6% less " ..
          "Physical damage to you, Curse of Tongues 6% less magic damage. NPC attacks never critically strike you.",
      loop = "Bind your Voidwalker; Covenant Lash for threat, Soul Siphon to recover; Intercession before a " ..
          "big hit.",
      spells = {
        ["Shadow Ward"] = "Becomes Dark Intercession.",
        ["Summon Voidwalker"] = "Becomes Bind: Voidwalker: a Voidwalker binds to you as Covenant Armor.",
        ["Searing Pain"] = "While bound: Covenant Lash, an instant 10-yard lash for 80% of your spell power as " ..
            "Shadowflame damage with 100% more threat.",
        ["Drain Life"] = "While bound: Soul Siphon, a 3 sec channel you can move in (70% speed): 45% of your " ..
            "spell power and 1.25% of your maximum health back each second; its victim Hollowed (16% less damage " ..
            "to you) for 15 sec.",
        ["Curse of Weakness"] = "Its victim deals 6% less Physical damage to you.",
        ["Curse of Tongues"] = "Its victim deals 6% less magic damage to you.",
      },
      mods = {
        { name = "Abyssal Plate",
          text = "Armor past the cap counts for more: 1.6% less physical damage for each 1,000 (18% at most)." },
        { name = "Nether Insulation",
          text = "While bound, magic damage taken is 18% lower." },
        { name = "Hungry Covenant",
          text = "Covenant Lash gives back 1% of your base mana and heals you for 0.5% of your maximum health, once " ..
              "every 2 sec." },
        { name = "Blood Pact",
          text = "While bound, Blood Strike shields you for 2% of your maximum health for 4 sec, once every 8 sec." },
        { name = "Earthen Pact",
          text = "While bound, your own Earth Shield healing you also shields you for 1% of your maximum health for " ..
              "4 sec, once every 8 sec." },
        { name = "Deep Extraction",
          text = "Soul Siphon heals 2.25% of your maximum health a tick." },
        { name = "Siphoning Ward",
          text = "Each Soul Siphon tick also shields you for 1% of your maximum health for 3 sec, adding to what is " ..
              "left, up to 3%." },
        { name = "Unfettered Drain",
          text = "Soul Siphon no longer slows you and reaches 30 yards, and its victim is Hollowed for 20% instead " ..
              "of 16%." },
        { name = "Corrupted Drain",
          text = "Soul Siphon on your Corruption target deals 15% more, heals 0.5% more a tick, and makes it last 1 " ..
              "sec longer a tick (up to 6 sec for each cast)." },
        { name = "Frostbound Siphon",
          text = "Soul Siphon on your Frost Fever target also deals 10% of your spell power as Frost damage and " ..
              "heals 0.25% more a tick." },
        { name = "Guardian Manifest",
          text = "Dark Intercession reduces damage taken by 22%." },
        { name = "Legion's Rebuke",
          text = "During Intercession, Covenant Lash hits up to 7 more enemies for 75% of its damage." },
        { name = "Frequent Petition",
          text = "Dark Intercession's cooldown is 24 sec, and it heals you for 2% of your maximum health." },
        { name = "Judgment of the Void",
          text = "Judgment during Dark Intercession lashes its target for 25% of your spell power as Shadowflame " ..
              "damage, once every 6 sec." },
        { name = "Blood Intercession",
          text = "While bound, Blood Boil brings Dark Intercession back 2 sec sooner and shields you for 1% of your " ..
              "maximum health for 4 sec, once every 8 sec." },
      },
      builds = {
        { name = "Physical Pact", mods = { "Abyssal Plate", "Deep Extraction", "Guardian Manifest" },
          text = "Armor, deep drains, a stronger defensive." },
        { name = "Magic Endurance", mods = { "Nether Insulation", "Siphoning Ward", "Frequent Petition" },
          text = "Magic mitigation, warding drains, frequent recovery." },
        { name = "Lashing Pack Tank", mods = { "Hungry Covenant", "Unfettered Drain", "Legion's Rebuke" },
          text = "Lash after lash, a Siphon on the move, a wide Intercession cleave." },
      },
    },
    { id = 49,
      name = "Rune of the Hungering Rift",
      role = "Ranged DPS (Warlock, Affliction)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_HungeringRift",
      keywords = "warlock affliction shadow bolt corruption rift lash damage over time drain soul death coil " ..
          "immolate haunt shadow word pain seed of corruption curse of agony aoe pack",
      slots = { "Maw", "Anchor", "Appetite" },
      builtFrom = "Shadow Bolt on your Corruption target, Seed of Corruption",
      spentWith = "The Rifts' lashes (automatic)",
      resource = "Up to 3 Rifts, 6 sec each",
      core = "Shadow Bolt on your Corruption target opens a Hungering Rift on it for 6 sec. Up to 3 Rifts can be " ..
          "open at once, each on a different enemy; a fourth closes the oldest. Every 2 sec each Rift lashes its " ..
          "host for 25% of your spell power as Shadow damage, and every other enemy with your Corruption within 8 " ..
          "yards of it for 30% of that, 5% more for each of your damage over time effects on the enemy struck (up " ..
          "to 5). Shadow Bolt on a Rift's host renews it and makes its next lash deal 20% more. Seed of " ..
          "Corruption: its detonation opens a Rift on the seeded enemy (renews the one there), and leaves your " ..
          "Corruption on every enemy it strikes that lacks it. Drain Soul: while you channel it on a Rift's host, " ..
          "that Rift lashes every 1.5 sec. Death Coil: a hit on a Corruption target opens or renews a Rift there.",
      loop = "Corruption and your other damage over time effects, then Shadow Bolt to open a Rift; in a pack, Seed " ..
          "of Corruption on a Rift-less enemy, over and over.",
      mods = {
        { name = "Devouring Maw",
          text = "Lashes deal 60% more to their host." },
        { name = "Gaping Maw",
          text = "Lashes strike the other Corruption targets for 50% instead of 30%, within 12 yards." },
        { name = "Brood Maw",
          text = "A Seed of Corruption detonation on a Rift's host makes that Rift lash at once (it keeps its " ..
              "rhythm)." },
        { name = "Hellmaw",
          text = "Each enemy a lash strikes that carries your Immolate also takes 20% of your spell power as Fire " ..
              "damage." },
        { name = "Haunted Maw",
          text = "Lashes deal 60% more to a host carrying your Haunt, and make Haunt last 1 sec longer (up to 4 sec " ..
              "a cast)." },
        { name = "Lingering Rift",
          text = "Rifts last 8 sec instead of 6 (a fourth lash)." },
        { name = "Open Wound",
          text = "A Rift stays where it opened, reaching its host within 20 yards; each lash in a row deals 15% " ..
              "more (45% at most)." },
        { name = "Fourth Mouth",
          text = "Up to 4 Rifts at once." },
        { name = "Painful Anchoring",
          text = "Lashes deal 30% more to enemies carrying your Shadow Word: Pain." },
        { name = "Seeded Ground",
          text = "A Rift a Seed of Corruption opens lashes at once." },
        { name = "Lingering Torment",
          text = "Each lash leaves 50% of its damage again as Shadow damage over 6 sec on every enemy it strikes." },
        { name = "Last Gasp",
          text = "Every third lash of a Rift erupts for 27% of your spell power on up to 5 enemies near its host; " ..
              "if the host dies first, it erupts for half." },
        { name = "Endless Appetite",
          text = "Each lash makes its Rift last 1 sec longer (up to 4 sec a Rift); when the host dies, the Rift " ..
              "moves to a Corruption target within 15 yards." },
        { name = "Doom Echo",
          text = "Every third lash of a Rift also deals 60% of your spell power as Shadow damage to each enemy it " ..
              "strikes that carries your Curse of Agony." },
        { name = "Collapsing Rift",
          text = "When a Rift closes (it runs out or a new one replaces it), it collapses for 27% of your spell " ..
              "power on its host and every Corruption target within 8 yards." },
      },
      builds = {
        { name = "The Glutton", mods = { "Devouring Maw", "Open Wound", "Lingering Torment" },
          text = "One target, eaten alive." },
        { name = "The Many-Mouthed", mods = { "Gaping Maw", "Fourth Mouth", "Endless Appetite" },
          text = "Corruption on the pack; Rifts on all of it." },
        { name = "The Brood", mods = { "Brood Maw", "Seeded Ground", "Last Gasp" },
          text = "Seeds that burst into Rifts across the crowd." },
      },
    },
    { id = 50,
      name = "Rune of Howling North",
      role = "Melee DPS (Death Knight, Frost)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_HowlingNorth",
      keywords = "death knight frost howling blast obliterate frost strike northwind gale storm icy touch chains of " ..
          "ice horn of winter death and decay death strike frost fever",
      slots = { "Gale", "Wind", "Winter" },
      builtFrom = "Howling Blast (Northwind), Obliterate and Frost Strike (Gale Force)",
      spentWith = "Obliterate at 5 Gale Force",
      resource = "Gale Force, up to 5; Northwind on up to 5 enemies for 18 sec",
      core = "Howling Blast marks every enemy it hits (up to 5) with Northwind for 18 sec and calls up the " ..
          "Northwind gale about them: every second, ice and wind shred each marked enemy for 7% of your attack " ..
          "power as Frost damage. Obliterate and Frost Strike on a marked enemy whip the gale up: a stack of Gale " ..
          "Force (20 sec, up to 5), each making the gale deal 8% more; Icy Touch on a marked enemy whips it up 2. " ..
          "Frost Strike on a marked enemy also deals 12% of your attack power as Frost damage. Obliterate on a " ..
          "marked enemy at 5 stacks unleashes the Howling Storm: 100% of your attack power as Frost damage to " ..
          "every marked enemy, and the gale calms. Chains of Ice on a marked enemy freezes the ground under it for " ..
          "4 sec: 10% of the higher of your spell power and attack power as Frost damage each second to up to 3 " ..
          "enemies. The gale and the storm grow with your Frost damage bonuses.",
      loop = "Howling Blast to mark the pack, Obliterate and Frost Strike to whip the gale up, Obliterate at 5 " ..
          "to unleash the storm.",
      mods = {
        { name = "Glacial Edge",
          text = "The gale deals 25% more damage." },
        { name = "Rimeblade",
          text = "Obliterate on a marked enemy tears a rime blade out of the gale: 40% of your attack power as " ..
              "Frost damage, piercing up to 2 enemies behind it for half." },
        { name = "Winter's Reach",
          text = "Obliterate and Frost Strike whip the gale up 2 stacks instead of 1." },
        { name = "Eye of the Storm",
          text = "The Howling Storm deals 60% more damage." },
        { name = "Rime Shards",
          text = "Each gale tick chips a rime shard off its enemy into one other enemy within 5 yards for 30% of " ..
              "the tick." },
        { name = "Sharpened Wind",
          text = "Icy Touch on a marked enemy whips the gale up 4 stacks instead of 2." },
        { name = "Frozen Ground",
          text = "The frozen ground deals 50% more damage and slows its enemies by 25%." },
        { name = "Winter's Return",
          text = "Frost Strike's wind deals 24% of your attack power instead of 12%." },
        { name = "Horn of the North",
          text = "Horn of Winter blows a gust through the gale: 30% of your attack power as Frost damage to every " ..
              "marked enemy, and 2 stacks of Gale Force." },
        { name = "Decaying Ice",
          text = "The gale deals 40% more damage to enemies in your Death and Decay." },
        { name = "Northern Endurance",
          text = "The Howling Storm makes you 10% faster for 5 sec, and your next Frost Strike within 6 sec deals " ..
              "50% more." },
        { name = "Icy Wound",
          text = "The Howling Storm leaves 30% of its damage again on each enemy as Frost damage over 6 sec." },
        { name = "Cold Recovery",
          text = "The gale calms to 1 stack of Gale Force after the storm instead of none." },
        { name = "Winter's Mending",
          text = "After the Howling Storm, your next Death Strike within 6 sec heals 30% more." },
        { name = "Glacial Flow",
          text = "The gale deals 50% more damage to your Frost Fever targets." },
      },
      builds = {
        { name = "The Blizzard", mods = { "Winter's Reach", "Horn of the North", "Icy Wound" },
          text = "Storm after storm over the pack." },
        { name = "The Whiteout", mods = { "Glacial Edge", "Decaying Ice", "Cold Recovery" },
          text = "A gale that never calms." },
        { name = "The Frost Striker", mods = { "Eye of the Storm", "Winter's Return", "Glacial Flow" },
          text = "One enemy, and the wind behind every Frost Strike." },
      },
    },
    { id = 51,
      name = "Rune of Trueshot",
      role = "Ranged DPS (Hunter, Marksmanship)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_Trueshot",
      keywords = "hunter marksmanship aimed shot trueshot aim pierce hunters mark arcane shot chimera shot multi " ..
          "shot silencing shot serpent sting steady shot execute",
      slots = { "Shot", "Mark", "Recovery" },
      builtFrom = "Steady Shot and Arcane Shot (Aim)",
      spentWith = "Trueshot (in Aimed Shot's place)",
      resource = "Aim, up to 5",
      core = "Aimed Shot becomes Trueshot: a 1.5 sec windup standing still (haste shortens it; moving cancels it at " ..
          "no cost), on Aimed Shot's cost and 10 sec cooldown. Aim: each Steady Shot and Arcane Shot that hits " ..
          "gives you 1 Aim (up to 5; 20 sec, renewed by each). Each Steady Shot also takes 1 sec off Trueshot's " ..
          "cooldown. Trueshot spends all your Aim: a shot for 100% of your ranged weapon damage plus 70% of your " ..
          "ranged attack power, plus 25% of your ranged attack power for each Aim spent, as Physical damage (it " ..
          "can critically strike; armor applies). It pierces up to 4 enemies behind its target for 20% of its hit. " ..
          "On your Hunter's Mark target it leaves Exposed Target for 6 sec: your next Arcane Shot or Chimera Shot " ..
          "there deals 20% more. Multi-Shot makes your next Trueshot within 8 sec fly a wider line and its pierce " ..
          "deal 20% more; Silencing Shot makes it also deal 30% of your ranged attack power as Arcane damage to its " ..
          "target.",
      loop = "Steady Shot and Arcane Shot build Aim; Trueshot from a standstill whenever it is ready.",
      mods = {
        { name = "Piercing Shot",
          text = "Trueshot's pierce deals 40% of its hit instead of 20%." },
        { name = "Wide Trajectory",
          text = "Trueshot always flies the wide line (as after Multi-Shot), pierces up to 6, and the pierced take " ..
              "50% more." },
        { name = "Marked Ricochet",
          text = "Trueshot on your marked target also bounces to 2 enemies within 8 yards for 30% of its hit." },
        { name = "Scattered Aim",
          text = "Multi-Shot gives 2 Aim for each enemy it hits past the first (4 at most), and Aim holds up to 7." },
        { name = "Arcane Calibration",
          text = "Silencing Shot's payload also strikes every pierced enemy for 75% of your ranged attack power as " ..
              "Arcane damage." },
        { name = "Perfect Shot",
          text = "Trueshot deals 25% more to its target." },
        { name = "Marked Weakness",
          text = "Exposed Target makes your next 2 Arcane Shots or Chimera Shots there deal 60% more instead of one " ..
              "20%." },
        { name = "Arcane Arrow",
          text = "Silencing Shot's payload deals 110% of your ranged attack power instead of 30%." },
        { name = "Venom Arrow",
          text = "Trueshot on your Serpent Sting target also deals 40% of your ranged attack power as Nature " ..
              "damage." },
        { name = "Steady Aim",
          text = "Trueshot winds up for 2.5 sec instead, but each Aim adds 45% of your ranged attack power instead " ..
              "of 25%." },
        { name = "Deadeye",
          text = "Trueshot has 6% more critical strike chance for each Aim it spends (30% at 5)." },
        { name = "Executioner",
          text = "Trueshot deals 50% more to an enemy below 35% health." },
        { name = "Follow-Up Shot",
          text = "After Trueshot, your next Arcane Shot within 6 sec deals 35% more and gives 2 more Aim." },
        { name = "Steady Recovery",
          text = "After Trueshot, your next 2 Steady Shots cast 50% faster and each takes 2 sec off Trueshot's " ..
              "cooldown instead of 1." },
        { name = "Quick Recovery",
          text = "Trueshot finishes Arcane Shot's cooldown, and Arcane Shot gives 2 Aim instead of 1." },
      },
      builds = {
        { name = "The Sniper", mods = { "Marked Ricochet", "Perfect Shot", "Follow-Up Shot" },
          text = "Build the Aim, then one great shot." },
        { name = "The Line Breaker", mods = { "Piercing Shot", "Steady Aim", "Deadeye" },
          text = "Everything in the line goes down." },
        { name = "The Arcane Marksman", mods = { "Arcane Calibration", "Arcane Arrow", "Quick Recovery" },
          text = "Silencing Shot loads the shot." },
      },
    },
    { id = 52,
      name = "Rune of Scarlet Benediction",
      role = "Healer (Paladin or Priest, Holy)",
      roles = { "HEALER" },
      icon = "Ability_Rune_ScarletBenediction",
      keywords = "priest paladin holy healer evoker preservation echo renew power word shield holy shock flash " ..
          "heal greater heal holy light flash of light beacon of light prayer of mending circle of healing " ..
          "prayer of healing verdant embrace reversion dream breath spiritbloom temporal anomaly stasis scarlet",
      slots = { "Echo", "Bloom", "Benediction" },
      builtFrom = "Holy Shock, Power Word: Shield or Renew (an Echo)",
      spentWith = "Holy Light, Flash of Light, Flash Heal or Greater Heal",
      resource = "Up to 4 Echoes; Benediction, up to 5",
      core = "Holy Shock, Power Word: Shield and Renew place a Scarlet Echo on their target for 15 sec (4 of " ..
          "yours at most). Your next Holy Light, Flash of Light, Flash Heal or Greater Heal releases every Echo " ..
          "you have placed: each Echoed ally is healed for 45% of it. Each Echo released grants a Benediction, " ..
          "up to 5. At 5, your next of those heals releases a Crimson Burst: up to 5 injured allies within 15 " ..
          "yards of its target are healed for 120% of it. Judging an enemy Echoes your Beacon of Light's ally.",
      loop = "Build up to four Echoes with your instants, then one big heal releases them all; every second or " ..
          "third release carries the Crimson Burst.",
      mods = {
        { name = "Verdant Embrace",
          text = "Binding Heal or Divine Favor becomes Verdant Embrace: leap to an ally and heal them for 350% " ..
              "of your spell power, Echoing them. 12 sec cooldown." },
        { name = "Resonant Echo",
          text = "Echoes heal for 60% of the releasing heal instead of 45%." },
        { name = "Scarlet Bloom",
          text = "Renew or Reversion also plants a Bloom; your next direct heal there opens it, healing the most " ..
              "injured other ally within 10 yards for 100% of your spell power." },
        { name = "Holy Resonance",
          text = "Holy Shock Echoes its target and your Beacon of Light's ally." },
        { name = "Prayerful Echo",
          text = "Each ally your Prayer of Mending lands on is Echoed." },
        { name = "Reversion",
          text = "Renew becomes Reversion: heals for 25% of your spell power every 2 sec for 12 sec, twice as " ..
              "often while its ally is below half health. It Echoes like Renew." },
        { name = "Echo Chamber",
          text = "Releasing your Echoes leaves one of them in place, once every 8 sec." },
        { name = "Lifebinder's Vow",
          text = "An Echo on your Beacon of Light's ally heals for 90% of the releasing heal instead of 45%." },
        { name = "Lingering Light",
          text = "An Echo's heal also heals 20% more of itself over 4 sec." },
        { name = "Circle of Petals",
          text = "Circle of Healing Echoes up to 2 of the allies it heals." },
        { name = "Dream Breath",
          text = "Prayer of Healing becomes Dream Breath: a 2 sec cast healing up to 5 allies in a 15 yard cone " ..
              "before you for 80% of your spell power and 30% more over 6 sec. With 5 Benediction it spends " ..
              "them and heals 4.5 times as much, and everyone it heals is Echoed." },
        { name = "Spiritbloom",
          text = "Greater Heal or Holy Light becomes Spiritbloom: a 2.5 sec cast healing an ally for 200% of " ..
              "your spell power and the 3 most injured allies within 15 yards for half of it. It counts as the " ..
              "heal it replaces. With 5 Benediction the others are healed in full and the Crimson Burst still " ..
              "goes off." },
        { name = "Temporal Anomaly",
          text = "Your 5th Benediction sends a bubble drifting 20 yards ahead of you over 6 sec, shielding each " ..
              "ally it touches for 20% of your spell power and Echoing the first." },
        { name = "Stasis",
          text = "Your 5th Benediction makes your next 2 Holy Light, Flash of Light, Flash Heal or Greater Heal " ..
              "within 10 sec instant." },
        { name = "Crimson Absolution",
          text = "The Crimson Burst heals 25% more and removes a harmful magic effect or disease from each ally " ..
              "it heals." },
      },
      builds = {
        { name = "Holy Paladin", mods = { "Holy Resonance", "Lifebinder's Vow", "Spiritbloom" },
          text = "Holy Shock and Judgement keep the Beacon Echoed; Holy Light releases it at 90%." },
        { name = "Holy Priest", mods = { "Prayerful Echo", "Reversion", "Dream Breath" },
          text = "Prayer of Mending spreads Echoes; Dream Breath cashes them in." },
        { name = "Preservation", mods = { "Scarlet Bloom", "Reversion", "Temporal Anomaly" },
          text = "Reversion plants Blooms to heal through, and a bubble drifts through the group." },
      },
    },
    { id = 53,
      name = "Rune of the Evergrove",
      role = "Healer (Druid, Restoration)",
      roles = { "HEALER" },
      icon = "Ability_Rune_Evergrove",
      keywords = "druid restoration healer rejuvenation stack stacking smart heal over time hot swiftmend " ..
          "wild growth lifebloom nourish tranquility innervate thorns heartwood evergreen grove",
      slots = { "Grove", "Seeking", "Bloom" },
      builtFrom = "Rejuvenation (stacking)",
      spentWith = "Swiftmend",
      resource = "Up to 3 Rejuvenations on each ally",
      core = "Rejuvenation stacks. Cast on your own Rejuvenation, it grows a Second, then a Third Rejuvenation on " ..
          "that ally, each healing half again as much as your Rejuvenation every 3 sec for 15 sec; cast on a full " ..
          "stack, it renews them all. It seeks: Rejuvenation on an ally above 90% health, or on one already holding " ..
          "the full stack, grows on the most injured ally within 30 yards without a full stack instead. Swiftmend " ..
          "heals 20% more for each extra Rejuvenation on its target and leaves them there. Wild Growth grows a " ..
          "stack on up to 2 of the allies it heals that carry your Rejuvenation.",
      loop = "Triple Rejuvenation on whoever takes the hits, spread the rest by seeking, Swiftmend the full stacks.",
      mods = {
        { name = "Deep Roots",
          text = "Your extra Rejuvenations heal 20% more." },
        { name = "Fourfold Grove",
          text = "Rejuvenation stacks up to 4 times." },
        { name = "Heartwood",
          text = "Your own Rejuvenation heals 25% more for each extra Rejuvenation on its ally." },
        { name = "Nourishing Grove",
          text = "Nourish on an ally with your full stack renews all their Rejuvenations, as a Rejuvenation would, " ..
              "and heals 8% more for each of your Rejuvenations on them." },
        { name = "Thorned Grove",
          text = "Your extra Rejuvenations on an ally with your Thorns heal 25% more." },
        { name = "Wild Seeding",
          text = "Wild Growth grows a stack on up to 4 allies instead of 2." },
        { name = "Evergreen",
          text = "Your Rejuvenations, your own and the extra ones, last 18 sec instead of 15." },
        { name = "Lifebound",
          text = "Lifebloom's bloom renews the full stack on its ally (their own Rejuvenation too), or grows a " ..
              "stack, or plants your Rejuvenation there." },
        { name = "Tranquil Grove",
          text = "Tranquility grows a stack on each ally it heals that carries your Rejuvenation, once every 8 sec." },
        { name = "Quickening Grove",
          text = "Swiftmend on a full stack does not consume your Rejuvenation there." },
        { name = "Verdant Swiftmend",
          text = "Swiftmend heals 40% more for each extra Rejuvenation instead of 20%." },
        { name = "Overgrowth",
          text = "Swiftmend on a full stack also heals up to 4 injured allies within 10 yards for 50% of its heal." },
        { name = "Grove Shelter",
          text = "An ally whose stack you grow full or renew in full is shielded for 60% of your spell power for 6 " ..
              "sec, once every 12 sec for each ally." },
        { name = "Wild Bloom",
          text = "Wild Growth heals 15% more on an ally for each of your Rejuvenations on them." },
        { name = "Innervating Grove",
          text = "Innervate on an ally with your Rejuvenation grows it to the full stack." },
      },
      builds = {
        { name = "The Deep Grove", mods = { "Fourfold Grove", "Evergreen", "Verdant Swiftmend" },
          text = "Four deep, everywhere, for longer, then Swiftmend." },
        { name = "The Wild Garden", mods = { "Deep Roots", "Wild Seeding", "Overgrowth" },
          text = "Wild Growth spreads the stacks; Swiftmend overflows." },
        { name = "The Patient Root", mods = { "Heartwood", "Quickening Grove", "Grove Shelter" },
          text = "Full stacks that stay, and a shield with them." },
      },
    },
    { id = 54,
      name = "Rune of Iron Reckoning",
      role = "Tank (Warrior, Protection)",
      roles = { "TANK" },
      icon = "Ability_Rune_IronReckoning",
      keywords = "warrior protection tank shield block shield slam bulwark absorb revenge thunder clap devastate " ..
          "rend shockwave concussion blow last stand shield wall iron reckoning",
      slots = { "Impact", "Empowerment", "Hold" },
      builtFrom = "Shield Block (the Iron Bulwark)",
      spentWith = "Shield Slam (the Iron impact)",
      resource = "What the bulwark absorbed, for 14 sec",
      core = "Shield Block raises an Iron Bulwark about you for 14 sec, absorbing up to 60% of your maximum health " ..
          "from every side. Shield Slam takes 5 sec off Shield Block's cooldown, Revenge 3 and Devastate 2. Each " ..
          "attack you block while the bulwark holds mends you for 1.2% of your maximum health, no limit. Shield " ..
          "Slam in that time releases an Iron impact once: 20% of Shield Slam's hit plus all the bulwark has " ..
          "absorbed (that part at most 150% of your attack power), to every enemy within 8 yards of you, no limit; " ..
          "the bulwark stays. Each enemy the impact hits mends you for 10.5% of your maximum health, at least 2 " ..
          "enemies' worth, 8 at most (21% to 84%). In the bulwark, Revenge makes the impact 20% " ..
          "stronger, Thunder Clap makes it reach 10 yards, and Devastate makes it 15% stronger.",
      loop = "Shield Block into the pull, block and Revenge while it holds, then Shield Slam to release it.",
      mods = {
        { name = "Crushing Reprisal",
          text = "The Iron impact deals 30% more damage." },
        { name = "Wide Reckoning",
          text = "The Iron impact deals 30% more damage to every enemy past its first." },
        { name = "Immovable",
          text = "The impact is released when the bulwark ends instead of on Shield Slam, for 125%; Shield Slam in " ..
              "the bulwark still adds its share." },
        { name = "Shockwave Reckoning",
          text = "Shockwave in the bulwark releases the impact once more, for 60% of its damage and 25% of its " ..
              "mending." },
        { name = "Concussive Reckoning",
          text = "Concussion Blow in the bulwark makes the impact also deal 25% of your attack power to its first " ..
              "target." },
        { name = "Retaliation",
          text = "Revenge makes the impact 40% stronger instead of 20%." },
        { name = "Shaking Ground",
          text = "After Thunder Clap, the impact reaches 12 yards." },
        { name = "Sundering Force",
          text = "Devastate makes the impact 30% stronger instead of 15%." },
        { name = "Vengeful Devastation",
          text = "Devastate in the bulwark also makes your next Revenge deal 20% more." },
        { name = "Rending Impact",
          text = "The impact on your Rend target also makes it bleed for 30% of the impact over 6 sec." },
        { name = "Fortified Bulwark",
          text = "The bulwark absorbs 20% more." },
        { name = "Shielded Advance",
          text = "Shield Slam makes you 20% faster and absorbs 3.6% of your maximum health, for 4 sec." },
        { name = "Commanding Force",
          text = "The impact causes 60% more threat, and the enemies it hits deal you 4% less damage for 6 sec." },
        { name = "Last Bastion",
          text = "Revenge in the bulwark mends you for 1.5% of your maximum health for each enemy within 8 yards " ..
              "(12% at most)." },
        { name = "Wall of Iron",
          text = "The impact heals you for 2% of your maximum health, 5% under Shield Wall, once every 10 sec." },
      },
      builds = {
        { name = "The Anvil", mods = { "Immovable", "Retaliation", "Fortified Bulwark" },
          text = "Take everything, give it all back at once." },
        { name = "The Earthshaker", mods = { "Wide Reckoning", "Shaking Ground", "Commanding Force" },
          text = "Thunder Clap and hold the whole pack." },
        { name = "The Iron Wall", mods = { "Crushing Reprisal", "Sundering Force", "Wall of Iron" },
          text = "Devastate, slam and stand." },
      },
    },
    { id = 55,
      name = "Rune of the Crimson Tempo",
      role = "Melee DPS (Warrior, Arms or Fury)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_CrimsonTempo",
      keywords = "warrior arms fury mortal strike bloodthirst tempo beat crescendo wave overpower slam whirlwind " ..
          "execute rend heroic strike cleave hamstring victory rush sweeping strikes bladestorm death wish",
      slots = { "Rhythm", "Crescendo", "Cadence" },
      builtFrom = "Mortal Strike or Bloodthirst (Tempo)",
      spentWith = "the Crescendo (Mortal Strike or Bloodthirst at 4 Beats)",
      resource = "Beats, 1-4",
      core = "Mortal Strike or Bloodthirst opens a Tempo for 8 sec (a cast during it renews it). In the Tempo, each " ..
          "melee ability unlike the one before it adds a Beat, up to 4: Overpower, Slam, Whirlwind, Execute, Heroic " ..
          "Strike, Cleave, Rend, Hamstring, Victory Rush. Each Beat raises your Physical damage by 5%; using the " ..
          "same ability twice in a row loses one. At 4 Beats, your next Mortal Strike or Bloodthirst is a " ..
          "Crescendo: 150% more damage, and a Crescendo Wave breaks over its target and up to 4 other enemies " ..
          "within 8 yards for 57% of your attack power for each Beat spent, as Physical damage. A new Tempo opens. " ..
          "The first Overpower in a Tempo adds 2 Beats, the first Whirlwind makes it 2 sec longer, and Execute at 4 " ..
          "Beats releases the Wave at 50% (the Beats stay).",
      loop = "Mortal Strike (or Bloodthirst) opens the Tempo; use a different ability each time for 4 Beats " ..
          "(a repeat loses one), then Mortal Strike for the Crescendo wave.",
      mods = {
        { name = "Quickened Tempo",
          text = "Tempo lasts 10 sec instead of 8." },
        { name = "Forgiving Rhythm",
          text = "Repeating an ability no longer loses a Beat: it adds one." },
        { name = "Fifth Beat",
          text = "Beats stack to 5; the Crescendo deals 190% more instead of 150% (its Wave, 5 Beats, 285% of " ..
              "your attack power)." },
        { name = "Rending Beat",
          text = "Rend counts as two Beats, and your Rend ticks 20% harder in Tempo." },
        { name = "Sweeping Rhythm",
          text = "While Sweeping Strikes is on you, each Beat also strikes a second enemy for 40% of your weapon " ..
              "damage." },
        { name = "Thundering Crescendo",
          text = "The Crescendo Wave hits up to 8 other enemies and deals 20% more to them." },
        { name = "Bloodied Crescendo",
          text = "The Crescendo also bleeds its target for 60% of its hit over 6 sec." },
        { name = "Executioner's Crescendo",
          text = "After a Crescendo, your next Execute within 5 sec can be used at any health, costs no Rage and " ..
              "deals 80% more." },
        { name = "Bladestorm Finale",
          text = "Bladestorm at 4 Beats spends them: every spin deals 25% more and carries a Crescendo Wave at 40%." },
        { name = "Overpowering Crescendo",
          text = "A Crescendo makes Overpower usable for 5 sec, as if your target had dodged." },
        { name = "Battle Trance",
          text = "A Crescendo refunds 20 Rage." },
        { name = "Second Wind",
          text = "A Crescendo heals you for 3% of your maximum health." },
        { name = "Lingering Tempo",
          text = "A Crescendo leaves 1 Beat in the new Tempo, once every 15 sec." },
        { name = "Enraged Cadence",
          text = "While Death Wish is on you, each Beat gives 6% instead of 5%; each Crescendo takes 15 sec off " ..
              "Death Wish's cooldown." },
        { name = "Victorious Cadence",
          text = "Victory Rush can be used for 10 sec after any Crescendo, and counts as a Beat." },
      },
      builds = {
        { name = "The Conductor", mods = { "Fifth Beat", "Bloodied Crescendo", "Battle Trance" },
          text = "Long rotations, a huge Crescendo every cycle." },
        { name = "The Whirlwind", mods = { "Sweeping Rhythm", "Thundering Crescendo", "Second Wind" },
          text = "Packs: every Beat and Crescendo cleaves." },
        { name = "The Headsman", mods = { "Quickened Tempo", "Executioner's Crescendo", "Enraged Cadence" },
          text = "Crescendo into free Executes, at any health." },
      },
    },
    { id = 56,
      name = "Rune of the Festering Host",
      role = "Melee DPS (Death Knight, Unholy)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_FesteringHost",
      keywords = "death knight unholy scourge strike death coil husk ghoul burst disease plague frost fever blood " ..
          "plague raise dead bone shield death and decay pestilence corpse explosion unholy blight death pact " ..
          "gargoyle anti-magic shell blood strike",
      slots = { "Rot", "Burst", "Plague" },
      builtFrom = "Your diseases' ticks and Scourge Strike on them (a Husk)",
      spentWith = "Death Coil (bursts them)",
      resource = "Festering Husks, 1-3",
      core = "Every 3rd tick of your Frost Fever or Blood Plague raises a Festering Husk beside the enemy it ticks " ..
          "on (once every 4 sec at most), and so does Scourge Strike on an enemy carrying one of them. A Husk lasts " ..
          "15 sec: a mindless ghoul attacking that enemy every 2 sec for 16% of your attack power as Shadow damage. " ..
          "Up to 3 at once (a 4th replaces the oldest). Death Coil bursts every Husk within 10 yards of its target; " ..
          "bursting 3 or more gives back your rune nearest ready. Bursting together they feed each other: each " ..
          "deals 31% of your attack power as Shadow damage for every Husk bursting (93% each at 3) to the enemy it " ..
          "attacked, and a tenth of that to the other enemies within 6 yards of it, giving them your diseases. Your " ..
          "ghoul's Claw on a Husk's enemy makes the Husks attack 20% faster for 6 sec; a Husk in your Death and " ..
          "Decay bursts for 50% more; Pestilence bursts your Husks within 10 yards of its target at 70%.",
      loop = "Keep Frost Fever or Blood Plague up and the Husks rise on their own; Scourge Strike adds one. " ..
          "With 3 out, Death Coil bursts them together and hands a rune back.",
      mods = {
        { name = "Swollen Husks",
          text = "Bursts deal 40% more damage." },
        { name = "Shambling Horde",
          text = "Up to 5 Husks at once, and Blood Strike on an enemy with both your diseases raises one too, once " ..
              "every 30 sec." },
        { name = "Enduring Husks",
          text = "Husks last 20 sec and swing 15% harder." },
        { name = "Gnawing Husks",
          text = "Husks deal 25% more to your ghoul's target, and each Husk raised takes 10 sec off Raise Dead's " ..
              "cooldown." },
        { name = "Bone Husks",
          text = "Raising a Husk restores a Bone Shield charge, up to 3 every 20 sec; while Bone Shield holds, " ..
              "your Husks deal 35% more." },
        { name = "Corpse Echo",
          text = "Each bursting Husk has a 20% chance to raise a new Husk where it burst." },
        { name = "Defiling Burst",
          text = "A Husk in your Death and Decay bursts for 250% more instead of 50%." },
        { name = "Plague Burst",
          text = "Pestilence bursts Husks at 130% instead of 70%." },
        { name = "Corpse Explosion",
          text = "Corpse Explosion with a Husk of yours within 30 yards bursts every Husk for 130%; no corpse " ..
              "needed." },
        { name = "Blighted Burst",
          text = "Enemies hit by a burst also take 15% of it over 10 sec as Unholy Blight." },
        { name = "Virulence",
          text = "Bursts lengthen your diseases on every enemy they hit by 2 sec." },
        { name = "Ebon Plague",
          text = "Enemies hit by a burst take 15% more Shadow damage from you for 8 sec." },
        { name = "Death Pact",
          text = "Death Pact may consume a Husk instead of your ghoul, healing you for 20% of your maximum health." },
        { name = "Gargoyle's Host",
          text = "Your Gargoyle's strikes raise a Husk on their target, once every 8 sec." },
        { name = "Anti-Magic Feast",
          text = "Each Husk that bursts while Anti-Magic Shell is on you shields you for 2% of your maximum health." },
      },
      builds = {
        { name = "The Plaguebearer", mods = { "Swollen Husks", "Defiling Burst", "Ebon Plague" },
          text = "Grow three, stand in Death and Decay, Death Coil." },
        { name = "The Horde", mods = { "Shambling Horde", "Corpse Echo", "Virulence" },
          text = "A rolling army that spreads itself." },
        { name = "The Necromancer", mods = { "Gnawing Husks", "Plague Burst", "Gargoyle's Host" },
          text = "Pets everywhere: ghoul, gargoyle and Husks." },
      },
    },
    { id = 57,
      name = "Rune of the Returning Glaive",
      role = "Melee DPS (Demon Hunter, Havoc)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_ReturningGlaive",
      keywords = "demon hunter havoc throw glaive recall chaos strike charge anchor blade dance eye beam fel rush " ..
          "felblade chaos nova blur vengeful retreat fel barrage metamorphosis shadow",
      slots = { "Anchor", "Recall", "Fury" },
      builtFrom = "Chaos Strike, Blade Dance",
      spentWith = "Recall Glaive",
      resource = "Charges, up to 5 (7)",
      core = "Throw Glaive buries a Fel Glaive in its first target for 10 sec (Anchored); while it is buried, Throw " ..
          "Glaive becomes Recall Glaive (no cooldown of its own). Each Chaos Strike on the Anchored enemy deals 15% " ..
          "more for each Charge already there, then adds a Charge, up to 5; Blade Dance on it adds one (once a " ..
          "dance) and Eye Beam one every 0.5 sec. Recall Glaive, or the glaive running out, rips it back to your " ..
          "hand: every enemy on the line between you takes 120% of your attack power plus 15% a Charge as Shadow " ..
          "damage, the Anchored enemy 50% more. It can critically strike, and grows with your Shadow damage bonuses. " ..
          "Fel Rush through the Anchored enemy recalls it at 60%, the dash its line.",
      loop = "Throw Glaive buries the glaive in the enemy; Chaos Strike (and Blade Dance) it up to 5 Charges, " ..
          "then Recall Glaive rips it back through every enemy in the line.",
      mods = {
        { name = "Deep Anchor",
          text = "The glaive stays 15 sec and holds up to 7 Charges." },
        { name = "Twin Glaives",
          text = "Throw Glaive also buries a second glaive in its ricochet target (in its first target if there is " ..
              "none). Recall pulls both: the second mirrors the first's Charges and deals 30% of its recall." },
        { name = "Searing Anchor",
          text = "The Anchored enemy burns for 4% of your attack power as Shadow damage each second." },
        { name = "Demonic Anchor",
          text = "During Metamorphosis, Chaos Strike adds two Charges." },
        { name = "Felblade Anchor",
          text = "Felblade into the Anchored enemy adds three Charges." },
        { name = "Wide Recall",
          text = "The recall cuts a path 3 yards wide on each side instead of 1.5." },
        { name = "Rending Recall",
          text = "Enemies the recall cuts bleed for 20% of its hit over 6 sec." },
        { name = "Fel Rush Recall",
          text = "Fel Rush's recall deals 100% instead of 60%." },
        { name = "Nova Recall",
          text = "Chaos Nova within 8 yards of the Anchored enemy adds 3 Charges, then recalls the glaive, stunning " ..
              "every enemy it cuts for 1 sec." },
        { name = "Eye of the Glaive",
          text = "Eye Beam adds a Charge every 0.2 sec instead of 0.5." },
        { name = "Hungering Glaive",
          text = "Catching the glaive generates 5 Rage per Charge." },
        { name = "Glaive Momentum",
          text = "Catching a glaive with 5 or more Charges takes 4 sec off Throw Glaive's cooldown." },
        { name = "Blurred Catch",
          text = "Catching a glaive with 5 or more Charges gives you Blur for 4 sec. While it lasts, your Chaos " ..
              "Strikes deal 25% more." },
        { name = "Vengeful Catch",
          text = "Vengeful Retreat recalls the glaive at full strength as you leap." },
        { name = "Barrage Glaive",
          text = "Fel Barrage within 8 yards of the Anchored enemy adds a Charge every 0.25 sec." },
      },
      builds = {
        { name = "The Harpooner", mods = { "Deep Anchor", "Rending Recall", "Hungering Glaive" },
          text = "Seven Charges, one huge recall, a Rage refill." },
        { name = "The Ricochet", mods = { "Twin Glaives", "Wide Recall", "Glaive Momentum" },
          text = "Two glaives, wide lines, thrown again sooner." },
        { name = "The Fel Dancer", mods = { "Demonic Anchor", "Fel Rush Recall", "Blurred Catch" },
          text = "Metamorphosis, dash through, catch, dodge." },
      },
    },
    { id = 58,
      name = "Rune of the Condemned",
      role = "Melee DPS (Warrior, Arms)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_Condemned",
      keywords = "warrior arms rend condemned wound execute sentence axe mortal strike slam overpower whirlwind " ..
          "heroic strike cleave bladestorm berserker rage death wish",
      slots = { "Cut", "Sentence", "Oath" },
      builtFrom = "Rend (the Condemned), then Mortal Strike and Slam (Wounds)",
      spentWith = "Execute at 5 Wounds (the Sentence)",
      resource = "Wounds on the Condemned, 1-5",
      core = "Rend makes its target Condemned for 30 sec (one enemy at a time: Rend on another moves the mark, and " ..
          "its Wounds go). Mortal Strike (2 Wounds) and Slam striking the Condemned carve Wounds into it, up to 5; " ..
          "each raises your Physical damage to it by 3%. Overpower on it carves 2, Whirlwind striking it 1. At 5 " ..
          "Wounds (3 below 20% health), Execute can be used on the Condemned at any health: the Sentence. Execute " ..
          "strikes as usual, and the axe falls with it for 70% of your attack power for each Wound as Physical " ..
          "damage; the Wounds are spent. The axe grows with your Physical damage bonuses.",
      loop = "Rend the enemy to mark it, then Mortal Strike, Overpower, Slam or Whirlwind to carve 5 Wounds; " ..
          "Execute then works at any health and passes the Sentence.",
      mods = {
        { name = "Deep Cuts",
          text = "Each Wound raises your Physical damage to the Condemned by 5% instead of 3%." },
        { name = "Patient Blade",
          text = "Wounds stack to 7, and the Sentence needs 7 (5 below 20% health)." },
        { name = "Rending Cuts",
          text = "Your Rend on the Condemned ticks 15% harder for each Wound." },
        { name = "Measured Slam",
          text = "Slam on the Condemned carves 2 Wounds." },
        { name = "Cruel Strikes",
          text = "Heroic Strike and Cleave on the Condemned carve a Wound and cost 5 less Rage." },
        { name = "Heavy Sentence",
          text = "The axe deals 30% more." },
        { name = "Public Execution",
          text = "The axe deals 10% more, and also strikes up to 4 other enemies within 8 yards for 25% of it." },
        { name = "Bleeding Sentence",
          text = "The Sentence also bleeds the Condemned for 15% of the axe over 6 sec." },
        { name = "Sentence of Steel",
          text = "Each Bladestorm spin striking the Condemned carves a Wound, and each Sentence takes 30 sec off " ..
              "Bladestorm's cooldown." },
        { name = "Final Sentence",
          text = "The axe deals 60% more to an enemy below 35% health." },
        { name = "Blood Price",
          text = "A Sentence refunds 20 Rage." },
        { name = "Grim Resolve",
          text = "A Sentence heals you for 4% of your maximum health." },
        { name = "Open Wounds",
          text = "A Sentence leaves 1 Wound on the Condemned." },
        { name = "Berserker's Oath",
          text = "Berserker Rage carves 2 Wounds into the Condemned and gives 10 Rage." },
        { name = "Wrathful Oath",
          text = "While Death Wish is on you, Mortal Strike carves 3 Wounds; each Sentence takes 10 sec off Death " ..
              "Wish's cooldown." },
      },
      builds = {
        { name = "The Axeman", mods = { "Deep Cuts", "Heavy Sentence", "Blood Price" },
          text = "Carve five, the axe, again." },
        { name = "The Long Sentence", mods = { "Patient Blade", "Bleeding Sentence", "Open Wounds" },
          text = "Seven Wounds, a bleeding Sentence, one left behind." },
        { name = "The Gallows", mods = { "Rending Cuts", "Public Execution", "Wrathful Oath" },
          text = "The pack watches the Condemned fall." },
      },
    },
    { id = 59,
      name = "Rune of the Final Verdict",
      role = "Melee DPS (Paladin, Retribution)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_FinalVerdict",
      keywords = "paladin retribution zeal verdict judgement crusader strike divine storm exorcism hammer of wrath " ..
          "seal of righteousness consecration avenging wrath holy hammer sentence",
      slots = { "Zeal", "Verdict", "Sentence" },
      builtFrom = "Crusader Strike, Divine Storm, Exorcism, Hammer of Wrath",
      spentWith = "Judgement (the Verdict)",
      resource = "Zeal, up to 5",
      core = "Crusader Strike, Divine Storm, Exorcism and Hammer of Wrath each grant 1 Zeal (up to 5; it lasts 20 " ..
          "sec, renewed by each). Judgement spends all your Zeal and calls the Verdict on its enemy: a hammer of " ..
          "Light for 40% of your power plus 45% of your power for each Zeal spent, as Holy damage. It can " ..
          "critically strike. Your power is the higher of your Holy spell power and half your attack power. In " ..
          "Avenging Wrath, Crusader Strike grants 1 more Zeal; with Seal of Righteousness the Verdict also strikes " ..
          "with your seal once for each Zeal it spends; on an enemy below 20% health it finishes Hammer of Wrath's " ..
          "cooldown.",
      loop = "Crusader Strike, Divine Storm, Exorcism or Hammer of Wrath each give Zeal (up to 5); Judgement " ..
          "spends it all on the Verdict.",
      mods = {
        { name = "Fervent Strikes",
          text = "Crusader Strike grants 2 Zeal." },
        { name = "Exorcist Zeal",
          text = "Exorcism grants 2 Zeal and casts 50% faster." },
        { name = "Righteous Cadence",
          text = "Every 4th hit of your Seal of Righteousness grants 1 Zeal." },
        { name = "Storm of Zeal",
          text = "Divine Storm grants 1 Zeal for each enemy it strikes, up to 3 (2 on a lone enemy)." },
        { name = "Swift Judgement",
          text = "Judgement's cooldown is 8 sec instead of 10: more Verdicts, each on less Zeal." },
        { name = "Heavy Hammer",
          text = "The Verdict deals 25% more." },
        { name = "Echoing Verdict",
          text = "1.5 sec after the Verdict, a second hammer falls on its enemy for 30% of it." },
        { name = "Consecrated Verdict",
          text = "The Verdict on an enemy in your Consecration deals 30% more, and strikes every other enemy in it " ..
              "for 20% of it." },
        { name = "Exorcist Verdict",
          text = "The Verdict finishes Exorcism's cooldown and makes your next Exorcism instant. Exorcism also " ..
              "calls a lesser Verdict: 50% of a Verdict for the Zeal you hold, spending none." },
        { name = "Crusader Verdict",
          text = "The Verdict finishes Crusader Strike's cooldown. Your next Crusader Strike also deals 80% of your " ..
              "power as Holy damage." },
        { name = "Sentence",
          text = "The Verdict sentences its enemy for 10 sec: your Holy damage to it is 15% higher (the Verdict " ..
              "that lays it included)." },
        { name = "Final Judgement",
          text = "The Verdict deals 60% more to an enemy below 35% health." },
        { name = "Burning Sentence",
          text = "The Verdict's enemy burns for 25% of the Verdict's hit over 6 sec." },
        { name = "Zealous Momentum",
          text = "A Verdict on 4 or more Zeal gives you 25% attack and casting speed for 6 sec." },
        { name = "Wrathful Verdict",
          text = "Each Zeal the Verdict spends takes 4 sec off Avenging Wrath's cooldown." },
      },
      builds = {
        { name = "The Executioner", mods = { "Fervent Strikes", "Heavy Hammer", "Final Judgement" },
          text = "Strike, strike, judge, and finish it." },
        { name = "The Exorcist", mods = { "Exorcist Zeal", "Exorcist Verdict", "Sentence" },
          text = "Exorcism feeds the hammer, and the hammer feeds Exorcism." },
        { name = "The Consecrator", mods = { "Storm of Zeal", "Consecrated Verdict", "Burning Sentence" },
          text = "Stand in the Light and bring the hammer down on all of them." },
      },
    },
    { id = 63,
      name = "Rune of the Rising Dragon",
      role = "Melee DPS (Monk, Windwalker)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_RisingDragon",
      keywords = "monk windwalker dragon coil rising sun kick tiger palm blackout kick fists of fury spinning crane " ..
          "kick whirling dragon punch storm earth and fire jade nature combo",
      slots = { "Flow", "Dragon", "Spirit" },
      builtFrom = "Every new Windwalker strike (Dragon Coils)",
      spentWith = "Rising Sun Kick (Rising Dragon)",
      resource = "Dragon Coils, up to 5",
      core = "Each Windwalker strike you use (Tiger Palm, Blackout Kick, Rising Sun Kick, Fists of Fury, Spinning " ..
          "Crane Kick, Whirling Dragon Punch) that is not the same ability as your previous one adds a Dragon Coil " ..
          "(up to 5; it lasts 15 sec, renewed by each). Each Coil makes your Windwalker strikes deal 2% more. Fists " ..
          "of Fury's channel counts as one strike. Rising Sun Kick with 5 Coils becomes Rising Dragon: it spends " ..
          "the Coils and kicks as Rising Sun Kick, and a jade dragon bursts from its target for 75% of your attack " ..
          "power as Nature damage. It can critically strike. Your Storm, Earth, and Fire spirits echo it too.",
      loop = "Never use the same strike twice in a row: each different one adds a Coil. At 5 Coils, Rising " ..
          "Sun Kick releases the jade dragon.",
      mods = {
        { name = "Tiger Flow",
          text = "Tiger Palm adds 2 Coils." },
        { name = "Blackout Combo",
          text = "Blackout Kick right after Tiger Palm adds 2 Coils." },
        { name = "Fists of the Dragon",
          text = "Each Fists of Fury strike adds a Coil (4 a channel)." },
        { name = "Crane Flow",
          text = "Spinning Crane Kick adds a Coil for each combo point spent past 2 (3 more at 5)." },
        { name = "Unbroken Flow",
          text = "A repeated strike adds a Coil too, and each Coil gives 3% instead of 2%." },
        { name = "Greater Dragon",
          text = "The dragon deals 35% more." },
        { name = "Twin Dragons",
          text = "A second dragon follows 1 sec later for 35% of the first." },
        { name = "Coiling Dragon",
          text = "The dragon coils around its target, dealing 40% of its hit over 6 sec." },
        { name = "Dragon's Breath",
          text = "The dragon breathes on every enemy within 8 yards of its target, its target included, for 25% of " ..
              "its hit." },
        { name = "Serpent's Wake",
          text = "Rising Dragon finishes Whirling Dragon Punch's cooldown. Your next Whirling Dragon Punch deals " ..
              "50% more." },
        { name = "Storm Dragon",
          text = "Each Rising Dragon takes 10 sec off Storm, Earth, and Fire's cooldown." },
        { name = "Inner Peace",
          text = "Rising Dragon restores 40 Energy." },
        { name = "Blackout Strike",
          text = "Rising Dragon finishes Blackout Kick's cooldown. Your next 2 Blackout Kicks deal 100% more." },
        { name = "Dragon Combo",
          text = "Rising Dragon awards 3 combo points." },
        { name = "Ancient Dragon",
          text = "The dragon deals 60% more to an enemy below 35% health." },
      },
      builds = {
        { name = "The Tiger", mods = { "Tiger Flow", "Greater Dragon", "Inner Peace" },
          text = "Palm, kick, palm, and the big one." },
        { name = "The Fist", mods = { "Fists of the Dragon", "Twin Dragons", "Blackout Strike" },
          text = "One channel fills the coil; two dragons answer." },
        { name = "The Storm", mods = { "Unbroken Flow", "Serpent's Wake", "Storm Dragon" },
          text = "Spirits out, the dragon and the whirl, again and again." },
      },
    },
    { id = 60,
      name = "Rune of the Sworn Aegis",
      role = "Tank (Paladin, Protection)",
      roles = { "TANK" },
      icon = "Ability_Rune_SwornAegis",
      keywords = "paladin protection tank holy shield avenger's shield hammer of the righteous shield of " ..
          "righteousness hand of sacrifice righteous defense divine protection consecration judgement blessing of " ..
          "sanctuary burden oath aegis ward bodyguard party sworn",
      slots = { "Burden", "Aegis", "Vow" },
      builtFrom = "The damage you take, and take for your party",
      spentWith = "Avenger's Shield (the Aegis Wards)",
      resource = "Burden, up to your maximum health",
      core = "While Holy Shield is on you, 10% of the damage each party member within 30 yards takes is taken by " ..
          "you instead (the Oath). The damage you take builds Burden: 25% of what your target deals you, 3% of " ..
          "what other enemies deal you, and all you take for your party; up to your maximum health. Avenger's " ..
          "Shield sets it loose: 10% of the Burden as Holy damage to each enemy it hits, then an Aegis Ward on you " ..
          "of 150% of the Burden and on each party member within 30 yards of 7.5%, for 15 sec, added to what is " ..
          "left of the last. Hammer of the Righteous and Shield of Righteousness each take 3 sec off Avenger's " ..
          "Shield. Hand of Sacrifice's ally is Sworn: their next ward is twice as large. Righteous Defense adds 3% " ..
          "of your maximum health to the Burden, 1% more for each enemy at its ally. In Divine Protection the " ..
          "Burden gathers twice as fast.",
      loop = "Hold Holy Shield and face the boss; Hammer of the Righteous and Shield of Righteousness bring " ..
          "Avenger's Shield round; throw it when the shield glows.",
      mods = {
        { name = "Heavy Oath",
          text = "The Oath takes 15% of your party's damage instead of 10%, and the Burden gathers 125% of what " ..
              "you take for them." },
        { name = "Martyr's Resolve",
          text = "The Burden gathers 33% of your target's damage instead of 25%." },
        { name = "Shield of Grace",
          text = "Each attack Holy Shield blocks adds 0.5% of your maximum health to the Burden." },
        { name = "Consecrated Burden",
          text = "Each Consecration tick adds 0.25% of your maximum health to the Burden for each enemy in it (1% " ..
              "a second at most)." },
        { name = "Judged Burden",
          text = "Your Judgement adds 5% of your maximum health to the Burden." },
        { name = "Lasting Aegis",
          text = "The Aegis Wards last 22 sec and absorb 5% more." },
        { name = "Bulwark of Faith",
          text = "Your own ward is 7% larger; the party's are half as large." },
        { name = "Shared Aegis",
          text = "The party's wards are twice as large (15% of the Burden each)." },
        { name = "Righteous Echo",
          text = "Hammer of the Righteous adds 4.5% of your maximum health to every Aegis Ward still holding." },
        { name = "Avenger's Return",
          text = "Avenger's Shield hits 2 more enemies, and its Burden strike deals 60% more." },
        { name = "Hand of the Sworn",
          text = "Hand of Sacrifice's cooldown is 1 min shorter, and the Burden gathers 50% more while it lasts." },
        { name = "Divine Guardian",
          text = "Divine Protection's cooldown is 1 min shorter; it gives each party member within 30 yards a ward " ..
              "of 15% of your maximum health, and the Burden gathers three times as fast in it." },
        { name = "Righteous Intercession",
          text = "Righteous Defense adds 5% instead of 3%, and your target deals you 6% less damage for 6 sec." },
        { name = "Sanctified Oath",
          text = "The Oath's damage reaches you 35% lower (the Burden still gathers all of it)." },
        { name = "Unbroken Vow",
          text = "When your own Aegis Ward is used up, you are healed for 9% of your maximum health." },
      },
      builds = {
        { name = "The Shieldwall", mods = { "Martyr's Resolve", "Bulwark of Faith", "Righteous Intercession" },
          text = "Face the boss, carry its blows, keep the ward for yourself." },
        { name = "The Bodyguard", mods = { "Heavy Oath", "Shared Aegis", "Divine Guardian" },
          text = "Take their pain; every throw shields the whole party." },
        { name = "The Avenger", mods = { "Consecrated Burden", "Avenger's Return", "Righteous Intercession" },
          text = "Consecrate the pack and throw the Burden back at it." },
      },
    },
    { id = 61,
      name = "Rune of the Ashen Pyre",
      role = "Ranged DPS (Warlock, Destruction)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_AshenPyre",
      keywords = "warlock destruction fire immolate incinerate shadow bolt conflagrate chaos bolt soul fire " ..
          "shadowburn searing pain curse of doom rain of fire pyre cinders collapse ash",
      slots = { "Kindling", "Collapse", "Ash" },
      builtFrom = "Incinerate on your Immolate target",
      spentWith = "Conflagrate",
      resource = "Cinders, up to 5",
      core = "Immolate raises a Pyre on its enemy for as long as your Immolate lasts; Immolate on another enemy " ..
          "moves it there, Cinders and all. Each Incinerate or Shadow Bolt that hits the Pyre's enemy adds a " ..
          "Cinder (up to 5). Every 2 sec the Pyre burns its enemy for 5% of your spell power as Fire damage for " ..
          "each Cinder. Conflagrate on the Pyre's enemy collapses it: 50% of your spell power plus 40% for each " ..
          "Cinder as Fire damage to it, and 30% of that to up to 4 other enemies within 8 yards; the Cinders are " ..
          "spent. Conflagrate no longer consumes that Immolate. Chaos Bolt there adds 2 Cinders, Soul Fire 3; " ..
          "Shadowburn collapses it at 70%.",
      loop = "Immolate, three or four Incinerates, Conflagrate; Chaos Bolt when it is ready.",
      mods = {
        { name = "Dry Tinder",
          text = "A critical Incinerate or Shadow Bolt on the Pyre's enemy adds 2 Cinders." },
        { name = "Deep Pyre",
          text = "The Pyre holds 8 Cinders." },
        { name = "Searing Kindling",
          text = "Searing Pain on the Pyre's enemy adds 2 Cinders." },
        { name = "Smoldering Brand",
          text = "Your Immolate's ticks on the Pyre's enemy each add a Cinder." },
        { name = "Doom Kindling",
          text = "While your Curse of Doom is on the Pyre's enemy, the Pyre burns twice as hard." },
        { name = "Cataclysm",
          text = "The collapse deals 35% more to the Pyre's enemy." },
        { name = "Wildfire",
          text = "The collapse strikes the other enemies for 60% of its damage instead of 30%." },
        { name = "Updraft",
          text = "After a collapse, your next 3 Incinerates or Shadow Bolts cast 30% faster." },
        { name = "Chaos Collapse",
          text = "Chaos Bolt on the Pyre's enemy collapses the Pyre at 60% without spending its Cinders, and adds " ..
              "1 Cinder (not 2)." },
        { name = "Rekindle",
          text = "A collapse leaves 2 of its Cinders in the Pyre." },
        { name = "Smoldering Ash",
          text = "Every enemy the collapse strikes burns for 45% more of its damage over 6 sec." },
        { name = "Soul Ash",
          text = "Each Cinder a collapse spends takes 1.2 sec off your next Soul Fire within 10 sec (5 Cinders: " ..
              "instant)." },
        { name = "Rain of Ash",
          text = "A collapse rains ash on the Pyre's spot for 6 sec: 10% of your spell power as Fire damage each " ..
              "second to up to 5 enemies within 8 yards." },
        { name = "Kindled Soul",
          text = "Each Cinder a collapse spends raises your Fire damage by 5% for 10 sec (25% at most)." },
        { name = "Ashen Brand",
          text = "Conflagrate and your Immolate deal 40% more to the Pyre's enemy." },
      },
      builds = {
        { name = "The Furnace", mods = { "Deep Pyre", "Cataclysm", "Soul Ash" },
          text = "Eight Cinders, one huge collapse, an instant Soul Fire after it." },
        { name = "The Wildfire", mods = { "Smoldering Brand", "Wildfire", "Rain of Ash" },
          text = "Immolate the pack; every collapse spills over it." },
        { name = "The Chaos Pyre", mods = { "Doom Kindling", "Chaos Collapse", "Soul Ash" },
          text = "Doom on the Pyre, Chaos Bolt to break it twice a cycle." },
      },
    },
    { id = 62,
      name = "Rune of the Silver Aegis",
      role = "Healer (Priest, Discipline)",
      roles = { "HEALER" },
      icon = "Ability_Rune_SilverAegis",
      keywords = "priest discipline healer absorb shield power word shield penance flash heal binding heal renew " ..
          "prayer of mending pain suppression greater heal prayer of healing weakened soul ward vigil nova silver " ..
          "aegis",
      slots = { "Ward", "Vigil", "Penance" },
      builtFrom = "Your shields breaking",
      spentWith = "Penance",
      resource = "Vigils, up to 10",
      core = "Power Word: Shield also lays a Silver Ward on its ally: a shield of 120% of your spell power for 15 " ..
          "sec, added to what is left of the last, up to 400%. Each of your Power Word: Shields and Silver Wards " ..
          "that breaks gives you a Vigil (up to 10). Penance spends every Vigil as its last bolt lands, in a " ..
          "Silver Nova: its target and the 4 allies nearest it each gain a Silver Ward of 50% of your spell power " ..
          "for each Vigil (the Nova's Wards give no Vigils). Flash Heal or Binding Heal on an ally under Weakened " ..
          "Soul lays a Ward of 50%; Pain Suppression fills your Vigils and lays one of 300%; Renew on a Warded " ..
          "ally keeps the Ward 15 sec longer.",
      loop = "Shield whoever has no Weakened Soul, keep Renew and Prayer of Mending going, and Penance the tank " ..
          "when it is ready.",
      mods = {
        { name = "Tempered Ward",
          text = "Your Silver Wards absorb 40% more." },
        { name = "Hallowed Ward",
          text = "A Silver Ward that breaks heals its ally for 30% of its size." },
        { name = "Renewed Ward",
          text = "Renew lays a Silver Ward of 100% of your spell power on its ally." },
        { name = "Binding Ward",
          text = "Binding Heal lays a Silver Ward of 25% of your spell power on its ally and on you." },
        { name = "Mending Ward",
          text = "Each jump of your Prayer of Mending lays a Silver Ward of 40% of your spell power." },
        { name = "Steadfast Vigil",
          text = "Your shields also give a Vigil once they have absorbed half." },
        { name = "Deep Vigil",
          text = "The Silver Nova's Wards are 4% stronger for each Vigil it spends (40% at 10)." },
        { name = "Echoing Vigil",
          text = "The Silver Nova's Wards give half a Vigil each as they break." },
        { name = "Mending Vigil",
          text = "The first 3 jumps of each Prayer of Mending give a Vigil each." },
        { name = "Suppressing Vigil",
          text = "Pain Suppression's cooldown is 45 sec." },
        { name = "Radiant Penance",
          text = "The Silver Nova's Wards are 30% stronger." },
        { name = "Swift Penance",
          text = "Penance's cooldown is 8 sec." },
        { name = "Mending Penance",
          text = "The Silver Nova also heals each ally it wards for 25% of its Ward." },
        { name = "Greater Aegis",
          text = "Greater Heal also spends your Vigils: its ally gains a Silver Ward of 260% of your spell power " ..
              "for each Vigil." },
        { name = "Prayer of Shielding",
          text = "Prayer of Healing also spends your Vigils, as a Silver Nova 30% stronger on everyone it heals." },
      },
      builds = {
        { name = "The Bulwark", mods = { "Tempered Ward", "Steadfast Vigil", "Radiant Penance" },
          text = "Thick wards, a fast ring, a huge nova." },
        { name = "The Mending Choir", mods = { "Mending Ward", "Mending Vigil", "Mending Penance" },
          text = "Prayer of Mending feeds everything." },
        { name = "The Tank's Wall", mods = { "Hallowed Ward", "Steadfast Vigil", "Greater Aegis" },
          text = "The Vigils on one ally, a Greater Heal's wall." },
      },
    },
    { id = 64,
      name = "Rune of the Soul Reliquary",
      role = "Tank (Demon Hunter, Vengeance)",
      roles = { "TANK" },
      icon = "Ability_Rune_SoulReliquary",
      keywords = "demon hunter vengeance tank shear soul cleave immolation aura demon spikes spirit bomb soul " ..
          "barrier sigil of chains fiery brand throw glaive blur fel metamorphosis soul fragments heal reliquary",
      slots = { "Harvest", "Reliquary", "Feast" },
      builtFrom = "Shear and Immolation Aura (Soul Fragments)",
      spentWith = "Soul Cleave, Demon Spikes, Spirit Bomb, Soul Barrier",
      resource = "Soul Fragments, up to 10",
      core = "Each Shear shatters a Soul Fragment from its target, and Immolation Aura one from each enemy it " ..
          "burns at its first pulse and at its last. The fragments circle you, up to 10, each for 30 sec; past 10 " ..
          "the oldest is lost. Soul Cleave consumes every fragment you hold, each healing you for 6% of your " ..
          "maximum health. Demon Spikes consumes up to 3 so. Spirit Bomb consumes them all for damage instead: " ..
          "each adds 8% of your attack power as Fire damage to every enemy around you and heals you for 3%. Soul " ..
          "Barrier consumes them all into a barrier of 6% of your maximum health each.",
      loop = "Shear and Immolation Aura fill the ring; Soul Cleave or Demon Spikes when it hurts.",
      mods = {
        { name = "Rending Shear",
          text = "Each Shear has a 35% chance to shatter a second fragment." },
        { name = "Searing Harvest",
          text = "Immolation Aura's middle pulse shatters fragments too: 2 from your target and 1 from each other " ..
              "enemy it burns." },
        { name = "Chained Souls",
          text = "Sigil of Chains' cooldown is 30 sec shorter; as it pulls, your target shatters 3 fragments and " ..
              "each other enemy it holds 1." },
        { name = "Branded Harvest",
          text = "Fiery Brand's cooldown is 30 sec shorter; the branded enemy shatters a fragment each time you " ..
              "hit it, once a sec." },
        { name = "Glaive Harvest",
          text = "Each enemy Throw Glaive hits shatters a fragment." },
        { name = "Deep Reliquary",
          text = "Up to 15 fragments circle you instead of 10." },
        { name = "Ripened Souls",
          text = "A fragment that has circled you 4 sec or more heals 30% more." },
        { name = "Soul Ward",
          text = "While 4 or more fragments circle you, you take 5% less damage." },
        { name = "Demonic Reliquary",
          text = "In Fel Metamorphosis, fragments heal 35% more and each Shear shatters one more." },
        { name = "Blurred Reliquary",
          text = "Blur also consumes every fragment into an absorb of 9% of your maximum health each, for 10 sec." },
        { name = "Gorge",
          text = "Soul Cleave's fragments heal 20% more." },
        { name = "Lingering Feast",
          text = "Each fragment Soul Cleave consumes also heals 1.8% of your maximum health over 6 sec." },
        { name = "Volatile Souls",
          text = "Spirit Bomb's fragments deal 14% of your attack power each and heal 110% of a fragment's instead " ..
              "of half." },
        { name = "Bulwark of Souls",
          text = "Soul Barrier's cooldown is 10 sec shorter, and its fragments add 7.5% each." },
        { name = "Spiked Feast",
          text = "Demon Spikes consumes up to 5 fragments, and they heal 20% more." },
      },
      builds = {
        { name = "The Hoarder", mods = { "Searing Harvest", "Deep Reliquary", "Volatile Souls" },
          text = "Burn the pack, hold fifteen souls, blow them up." },
        { name = "The Glutton", mods = { "Rending Shear", "Ripened Souls", "Gorge" },
          text = "Let the souls ripen, then devour them all." },
        { name = "The Spiked Wall", mods = { "Branded Harvest", "Soul Ward", "Spiked Feast" },
          text = "Brand it, keep the ring full, eat on the spikes." },
      },
    },
    { id = 65,
      name = "Rune of the Thousand Whispers",
      role = "Ranged DPS (Priest, Shadow)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_ThousandWhispers",
      keywords = "priest shadow shadow word: pain mind sear mind blast mind flay shadow word: death vampiric touch " ..
          "devouring plague whispers psychic tide madness aoe thousand whispers",
      slots = { "Whispers", "Tide", "Madness" },
      builtFrom = "Shadow Word: Pain and Mind Sear ticks",
      spentWith = "Mind Blast or Shadow Word: Death",
      resource = "Whispers, up to 5 an enemy",
      core = "Each tick of your Shadow Word: Pain adds a Whisper to its enemy (up to 5); each tick of Mind Sear " ..
          "adds one to every enemy it strikes and leaves your Shadow Word: Pain on those without it; each tick of " ..
          "Mind Flay adds one to its target. Mind Blast unleashes a Psychic Tide at its target: every enemy within " ..
          "10 yards that carries your Whispers takes 16% of your spell power as Shadow damage for each Whisper, " ..
          "and Mind Blast's target takes 60% more. The Whispers are spent. Shadow Word: Death unleashes the Tide " ..
          "too.",
      loop = "Shadow Word: Pain and Vampiric Touch on the target, Mind Sear into the pack, then Mind Blast and " ..
          "Shadow Word: Death whenever they are ready.",
      mods = {
        { name = "Restless Whispers",
          text = "Whispers gather up to 8 on an enemy." },
        { name = "Vampiric Whispers",
          text = "Your Vampiric Touch's ticks add a Whisper to every enemy within 10 yards of its enemy." },
        { name = "Plague Whispers",
          text = "Your Devouring Plague's ticks add 2 Whispers to its enemy and deal 25% more damage." },
        { name = "Echoing Whispers",
          text = "A Tide leaves 2 Whispers on each enemy it strikes." },
        { name = "Searing Whispers",
          text = "Your Mind Sear also strikes its own target for half a tick, and adds a Whisper there." },
        { name = "Crashing Tide",
          text = "The Tide deals 30% more damage." },
        { name = "Undertow",
          text = "Enemies the Tide strikes take 10% more Shadow damage from you for 8 sec." },
        { name = "Deathly Tide",
          text = "Shadow Word: Death's Tide counts every Whisper twice." },
        { name = "Rising Tide",
          text = "Each enemy the Tide strikes takes 0.5 sec off Mind Blast's cooldown (2.5 sec at most)." },
        { name = "Tide of Pain",
          text = "The Tide renews your Shadow Word: Pain on every enemy it strikes and deals 15% more to them." },
        { name = "Lingering Madness",
          text = "Every enemy the Tide strikes takes 40% of it again as Shadow damage over 6 sec." },
        { name = "Shadowy Apparitions",
          text = "Each enemy the Tide strikes with 3 or more Whispers looses a Shadowy Apparition at another " ..
              "enemy: 30% of your spell power as Shadow damage." },
        { name = "Devouring Madness",
          text = "The Tide infects every enemy it strikes that lacks your Devouring Plague with Devouring " ..
              "Madness (your Devouring Plague's damage; yours stays where it is), and deals 20% more to enemies " ..
              "carrying either." },
        { name = "Searing Madness",
          text = "For 5 sec after a Tide, your Mind Sear deals 35% more damage." },
        { name = "Echoing Tide",
          text = "2 sec after a Tide, its echo strikes each enemy it struck for 35% of its damage." },
      },
      builds = {
        { name = "The Choir", mods = { "Restless Whispers", "Tide of Pain", "Devouring Madness" },
          text = "Eight Whispers on everyone, Pain and Plague spread by the Tide." },
        { name = "The Undertow", mods = { "Searing Whispers", "Undertow", "Searing Madness" },
          text = "Mind Sear never stops; every Tide makes it hit harder." },
        { name = "The Echoing Mind", mods = { "Echoing Whispers", "Crashing Tide", "Echoing Tide" },
          text = "Every Tide breaks twice and leaves Whispers behind." },
      },
    },
    { id = 66,
      name = "Rune of the Seraphic Form",
      role = "Healer (Priest / Druid)",
      roles = { "HEALER" },
      icon = "Ability_Rune_SeraphicForm",
      keywords = "priest druid holy restoration healer seraph wings guardian spirit tree of life circle of healing " ..
          "prayer of mending rejuvenation swiftmend renew nourish prayer of healing ancestral awakening crit " ..
          "radiance flare seraphic form",
      slots = { "Radiance", "Wings", "Flare" },
      builtFrom = "Your critical heals",
      spentWith = "Seraphic Flare",
      resource = "Radiance, up to 5",
      core = "You take the form of a seraph, for good. Your healing spells are 15% more effective. Your critical " ..
          "heals have a 50% chance to heal up to 3 other injured allies within 15 yards of the target for 30% of " ..
          "the critical heal (Wings of the Light), and heal the lowest-health party member within 40 yards for 90% " ..
          "of it (Guardian's Blessing). Every 5 sec each party member within 40 yards is healed for 6% of their " ..
          "maximum health (Divine Presence). Each critical heal gives a Radiance (up to 5); Seraphic Flare, in " ..
          "Guardian Spirit's place, spends them all: its target and the 4 injured allies nearest it are each " ..
          "healed for 90% of your spell power per Radiance. If a party member within 40 yards would die, they are " ..
          "healed for 150% of their maximum health instead, once every 5 min for the whole party (Guardian " ..
          "Seraph). Tree of Life's button changes the seraph's look.",
      loop = "Circle of Healing and Prayer of Mending on cooldown, Rejuvenation and Renew on the tank; press " ..
          "Seraphic Flare when the wings blaze.",
      mods = {
        { name = "Searing Halo",
          text = "Your heals have 5% more critical strike chance." },
        { name = "Circle of Radiance",
          text = "Circle of Healing heals 20% more, and each of its critical heals gives 2 Radiance." },
        { name = "Verdant Radiance",
          text = "Your Rejuvenation's ticks can be critical (the Wings and the Blessing follow); every two " ..
              "critical ticks give a Radiance." },
        { name = "Mending Feathers",
          text = "Every heal of your Prayer of Mending gives a Radiance, critical or not: its first as well as " ..
              "each jump." },
        { name = "Swift Ascent",
          text = "Swiftmend is always critical, and gives 2 Radiance." },
        { name = "Wide Wings",
          text = "Wings of the Light always releases, and reaches up to 4 allies." },
        { name = "Ancestral Seraph",
          text = "Guardian's Blessing heals for your Ancestral Awakening's share more (180% with its top rank)." },
        { name = "Renewing Blessing",
          text = "Guardian's Blessing has a 40% chance to lay your Renew on its ally if they have none." },
        { name = "Verdant Wings",
          text = "Wings of the Light heals allies carrying your Rejuvenation for 105% of the crit instead of 30%." },
        { name = "Radiant Presence",
          text = "Divine Presence pulses every 3 sec, and its pulses can be critical; every two critical pulses " ..
              "give a Radiance." },
        { name = "Blinding Flare",
          text = "Seraphic Flare heals 40% more." },
        { name = "Ascension",
          text = "Seraphic Flare has 50% more critical strike chance." },
        { name = "Guardian Flare",
          text = "Seraphic Flare's target receives 40% more of your healing for 10 sec, and each Flare takes 10 " ..
              "sec off Guardian Seraph's cooldown." },
        { name = "Rejuvenating Flare",
          text = "Seraphic Flare lays a 9 sec Rejuvenation on each ally it heals who has none." },
        { name = "Prayer of Light",
          text = "Prayer of Healing also spends your Radiance, as a Seraphic Flare 25% stronger." },
      },
      builds = {
        { name = "The Seraph", mods = { "Searing Halo", "Wide Wings", "Ascension" },
          text = "More crits, wider wings, a Flare that crits most of the time." },
        { name = "The Grove Angel", mods = { "Verdant Radiance", "Verdant Wings", "Rejuvenating Flare" },
          text = "Rejuvenation crits fill the wings, and the Flare plants more." },
        { name = "The Ancestral Guardian", mods = { "Mending Feathers", "Ancestral Seraph", "Guardian Flare" },
          text = "The Shaman's gift, and a safety net back to Guardian Spirit's pace." },
      },
    },
    { id = 82,
      name = "Rune of the Spirit Triad",
      role = "Melee DPS (Monk, Windwalker)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_SpiritTriad",
      keywords = "monk windwalker spirit triad fire storm earth fists of fury spinning crane kick whirling dragon " ..
          "punch rising sun kick tiger palm blackout kick storm earth and fire echo aoe pack nature",
      slots = { "Call", "Echo", "Triad" },
      builtFrom = "Fists of Fury, Spinning Crane Kick and Whirling Dragon Punch (the spirits)",
      spentWith = "The third spirit to arrive (the Triad)",
      resource = "Spirits at your side: Fire, Storm, Earth",
      core = "Your AoE strikes call the spirits: Fists of Fury the Fire spirit, Spinning Crane Kick the Storm " ..
          "spirit, Whirling Dragon Punch the Earth spirit. A spirit stays 15 sec; calling it again renews it. Each " ..
          "spirit at your side echoes every hit of your AoE strikes for 11% of its damage as its element, on the " ..
          "same enemy. When a call brings the third spirit (it was away, the other two are at your side), the " ..
          "Triad bursts on every enemy within 8 yards of you for 30% of your attack power as Nature damage; it can " ..
          "critically strike. While Storm, Earth, and Fire is up, its Earth and Fire spirits count as yours.",
      loop = "Use your AoE strikes on cooldown: each calls its spirit, the spirits echo the AoE, and the third to " ..
          "arrive sets off the Triad.",
      mods = {
        { name = "Lasting Spirits",
          text = "Your spirits stay 20 sec instead of 15." },
        { name = "Rising Earth",
          text = "Rising Sun Kick calls the Earth spirit too." },
        { name = "Kindled Palm",
          text = "Tiger Palm calls the Fire spirit too." },
        { name = "Spirits Embodied",
          text = "Storm, Earth, and Fire calls all three spirits and sets off a Triad." },
        { name = "Crane's Call",
          text = "Spinning Crane Kick at 5 combo points also calls a spirit that is away (Fire first, then Earth)." },
        { name = "Fierce Spirits",
          text = "Your spirits' echoes deal 30% more." },
        { name = "Burning Spirit",
          text = "The Fire spirit's echoes also burn their enemy for 50% of the echo over 6 sec." },
        { name = "Spirit Fists",
          text = "Your spirits also echo Tiger Palm, Blackout Kick and Rising Sun Kick, for half as much." },
        { name = "Raging Storm",
          text = "The Storm spirit's echoes deal twice as much." },
        { name = "Earthen Resonance",
          text = "Each spirit at your side makes your AoE strikes deal 4% more (12% with all three)." },
        { name = "Greater Triad",
          text = "The Triad deals 60% more." },
        { name = "Triad Harmony",
          text = "For 8 sec after a Triad your spirits' echoes deal 50% more." },
        { name = "Triad Flow",
          text = "Each Triad takes 10 sec off Fists of Fury's cooldown." },
        { name = "Crane Triad",
          text = "Each Triad awards 5 combo points." },
        { name = "Triad Echo",
          text = "3 sec after a Triad it bursts again for half." },
      },
      builds = {
        { name = "The Gathering", mods = { "Spirits Embodied", "Fierce Spirits", "Greater Triad" },
          text = "Call them all at once; let them roar." },
        { name = "The Crane", mods = { "Crane's Call", "Raging Storm", "Crane Triad" },
          text = "Spin, call, spin again." },
        { name = "The Open Hand", mods = { "Rising Earth", "Spirit Fists", "Triad Harmony" },
          text = "The spirits follow every strike." },
      },
    },
    { id = 83,
      name = "Rune of the Void Knight",
      role = "Melee DPS (Priest or Warlock, Shadow: a knight)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_VoidKnight",
      keywords = "priest shadow void knight melee weapon swing mind blast shadow word pain mind flay void lash " ..
          "vampiric touch devouring plague shadow word death instant weave rend hybrid warlock shadow bolt " ..
          "corruption curse of agony death coil shadowburn haunt unstable affliction seed of corruption",
      slots = { "Edge", "Rend", "Pain" },
      builtFrom = "Swings (Void Edge), then a shadow spell (a Weave)",
      spentWith = "Mind Blast, Shadow Bolt, Mortal Coil, Death Coil, Shadowburn or Haunt at 5 Weaves (Void Rend)",
      resource = "Weaves, up to 5",
      core = "Each melee swing that lands puts a Void Edge on your blade (one at a time). Your next shadow spell " ..
          "takes it: it is instant, strikes through your weapon for 50% of a swing as Shadow damage, and weaves a " ..
          "Weave (up to 5). Its shadow spells: Mind Blast, Shadow Word: Pain, Devouring Plague, Vampiric Touch, " ..
          "Shadow Word: Death and Void Lash; Shadow Bolt, Corruption, Curse of Agony, Mortal Coil, Shadowburn, " ..
          "Haunt, Unstable Affliction and Seed of Corruption; the Death Knight's Death Coil. Each shadow spell you " ..
          "cast charges your next 2 swings: each also strikes for 30% of your spell power as Shadow damage. Mind " ..
          "Blast, Shadow Bolt, Mortal Coil, Death Coil, Shadowburn or Haunt at 5 Weaves becomes Void Rend: the " ..
          "Weaves are spent, and the blade rends its target for 66% of your spell power for each Weave as Shadow " ..
          "damage (it can critically strike), its tear striking every other enemy within 8 yards for 15% of it, " ..
          "and your Shadow Word: Pain and Corruption spread to them. If you know Mind Flay, it becomes Void Lash: " ..
          "instant, melee range, a 3 sec cooldown, Mind Flay's whole channel in one blow.",
      loop = "Swing, spell, swing, spell: every swing readies an instant shadow spell, every spell charges your " ..
          "swings. Every fifth spell, a shadow strike rends.",
      mods = {
        { name = "Keen Edge",
          text = "Void Edge's strike through your weapon deals 100% of a swing instead of 50%." },
        { name = "Twin Edge",
          text = "Your blade holds 2 Void Edges, and a critical swing gives both." },
        { name = "Deep Charge",
          text = "Your void-charged swings deal 50% more." },
        { name = "Vampiric Edge",
          text = "Every third tick of your Vampiric Touch puts a Void Edge on your blade." },
        { name = "Devouring Edge",
          text = "Every second tick of your Devouring Plague on your target weaves a Weave." },
        { name = "Greater Rend",
          text = "Void Rend deals 30% more." },
        { name = "Lingering Void",
          text = "Void Rend leaves the void in the wound: 40% of it again over 6 sec." },
        { name = "Void Cleave",
          text = "Void Rend's tear deals 45% of it to the other enemies instead of 15%." },
        { name = "Death's Rend",
          text = "Shadow Word: Death with a Void Edge weaves 3 Weaves." },
        { name = "Collapsing Void",
          text = "Void Rend deals 60% more to an enemy below 35% health." },
        { name = "Unending Pain",
          text = "Void Rend renews your Shadow Word: Pain and Corruption on every enemy it reaches, its target " ..
              "too, and your Pain deals 20% more." },
        { name = "Plague Spread",
          text = "Void Rend spreads your Devouring Plague too." },
        { name = "Unbroken Weave",
          text = "Void Rend leaves 1 Weave." },
        { name = "Void Shroud",
          text = "Void Rend shields you for 15% of its damage." },
        { name = "Tormented Wound",
          text = "For 8 sec after a Void Rend your Shadow Word: Pain deals 60% more to its target." },
      },
      builds = {
        { name = "The Weaver", mods = { "Twin Edge", "Greater Rend", "Unbroken Weave" },
          text = "Two edges, a heavier blade, and the weave never quite ends." },
        { name = "The Plaguebearer", mods = { "Devouring Edge", "Void Cleave", "Plague Spread" },
          text = "The Plague weaves; the Rend tears it through the pack." },
        { name = "The Torturer", mods = { "Keen Edge", "Lingering Void", "Tormented Wound" },
          text = "The wound that does not close." },
      },
    },
    { id = 73,
      name = "Rune of the Magma Heart",
      role = "Ranged DPS (Shaman, Elemental)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_MagmaHeart",
      keywords = "shaman elemental fire nature flame shock lava burst chain lightning lightning bolt earth shock " ..
          "thunderstorm elemental mastery magma heart eruption lava pool aoe",
      slots = { "Overload", "Eruption", "Pool" },
      builtFrom = "Chain Lightning and Lightning Bolt on Flame Shocked enemies",
      spentWith = "Lava Burst",
      resource = "Magma, up to 10",
      core = "Each enemy your Chain Lightning or Lightning Bolt strikes that burns with your Flame Shock adds a " ..
          "Magma to your Heart (up to 10, for 30 sec). Lava Burst on an enemy burning with your Flame Shock " ..
          "erupts: 40% of " ..
          "your spell power plus 18% for each Magma as Fire damage to every enemy within 8 yards of it (up to 8); " ..
          "the Magma is spent. The eruption leaves a Lava Pool there for 8 sec: every second it burns every enemy " ..
          "in it for 5% of your spell power as Fire damage, and every enemy in it without your Flame Shock " ..
          "catches it. Elemental Mastery fills the Heart.",
      loop = "Flame Shock, Chain Lightning, Lightning Bolt until Lava Burst is ready, Lava Burst; the pool shocks " ..
          "the pack for the next Chain Lightning.",
      mods = {
        { name = "Overcharge",
          text = "A critical Chain Lightning or Lightning Bolt hit adds 3 Magma instead of 1." },
        { name = "Smoldering Core",
          text = "Your Flame Shock's ticks add Magma, 1 a second at most." },
        { name = "Earthen Core",
          text = "Earth Shock on an enemy burning with your Flame Shock adds 3 Magma." },
        { name = "Thunderous Heart",
          text = "Thunderstorm fills the Heart." },
        { name = "Fulgurite",
          text = "Lightning Bolt adds 2 Magma." },
        { name = "Violent Eruption",
          text = "The eruption deals 30% more." },
        { name = "Molten Core",
          text = "The eruption deals 60% more to Lava Burst's target." },
        { name = "Surging Magma",
          text = "After an eruption, your next 2 Chain Lightnings or Lightning Bolts are instant." },
        { name = "Aftershock",
          text = "2 sec after an eruption, the ground erupts again for 35% of it." },
        { name = "Flowing Lava",
          text = "Lava Burst's cooldown is 3 sec shorter." },
        { name = "Searing Pool",
          text = "Your Lava Pool burns twice as hard." },
        { name = "Obsidian Pool",
          text = "Enemies in your Lava Pool take 10% more of your Fire damage." },
        { name = "Shocking Pool",
          text = "Your Flame Shock deals 60% more to enemies in your Lava Pool." },
        { name = "Conductive Pool",
          text = "While your Lava Pool burns, Chain Lightning strikes 2 more enemies." },
        { name = "Heartfire Pool",
          text = "Every 2 sec your Lava Pool burns 2 or more enemies, it adds a Magma." },
      },
      builds = {
        { name = "The Caldera", mods = { "Smoldering Core", "Aftershock", "Heartfire Pool" },
          text = "The pack feeds the Heart; every eruption shakes twice." },
        { name = "The Forge", mods = { "Earthen Core", "Molten Core", "Searing Pool" },
          text = "Shock and burst one enemy; the pool burns hot under it." },
        { name = "The Storm Heart", mods = { "Thunderous Heart", "Surging Magma", "Conductive Pool" },
          text = "Thunderstorm fills it, the pool makes the lightning reach." },
      },
    },
    { id = 74,
      name = "Rune of the Infernal Legion",
      role = "Ranged DPS (Warlock, Demonology)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_InfernalLegion",
      keywords = "warlock demonology demons imps felguard legion pet shadow bolt incinerate soul fire chaos bolt " ..
          "searing pain immolate corruption demonic empowerment metamorphosis implosion wild imp",
      slots = { "Summoning", "Command", "Pact" },
      builtFrom = "Shadow Bolt and Incinerate",
      spentWith = "Soul Fire",
      resource = "Wild Imps, up to 6",
      core = "Each Shadow Bolt or Incinerate that hits calls a Wild Imp by its enemy for 15 sec (up to 6 out: a " ..
          "new one sends the oldest home). Every 2 sec each imp hurls a Fel Firebolt at your target for 11% of " ..
          "your spell power as Fire damage. Soul Fire casts 1 sec faster for each imp out (5 sec at most), and as " ..
          "it lands the legion implodes: every imp bursts on Soul Fire's target for 55% of your spell power as " ..
          "Fire damage, and 35% of that to up to 4 other enemies within 8 yards. Chaos Bolt calls 2 imps; in " ..
          "Metamorphosis, Shadow Bolt and Incinerate call 2.",
      loop = "Corruption and Immolate up, four or five Shadow Bolts, then a quick Soul Fire.",
      mods = {
        { name = "Twin Summons",
          text = "A critical Shadow Bolt or Incinerate calls 2 imps." },
        { name = "Searing Summons",
          text = "Searing Pain calls an imp, once every 6 sec." },
        { name = "Legion's Reach",
          text = "Your imps stay 20 sec, and up to 8 are out." },
        { name = "Felguard Vanguard",
          text = "Every 4th imp called brings a Felguard for 12 sec: its swings strike its enemy and 2 others " ..
              "for 22% of your spell power." },
        { name = "Infernal Brand",
          text = "Immolate calls 2 imps." },
        { name = "Violent Implosion",
          text = "Each imp's implosion deals 35% more." },
        { name = "Wide Implosion",
          text = "The implosion strikes the other enemies for 80% of it instead of 35%." },
        { name = "Soul Harvest",
          text = "Soul Fire deals 12% more for each imp it implodes." },
        { name = "Rising Legion",
          text = "Soul Fire calls a fresh imp once the legion has imploded." },
        { name = "Felguard's Arrival",
          text = "A Soul Fire that implodes 5 imps or more calls a Felguard for 10 sec." },
        { name = "Demonic Pact",
          text = "Each imp out raises your Fire and Shadow damage by 2%." },
        { name = "Burning Legion",
          text = "Fel Firebolts leave their enemy burning for 40% more of their damage over 6 sec." },
        { name = "Corrupted Legion",
          text = "Fel Firebolts deal 25% more to an enemy with your Corruption." },
        { name = "Frenzied Imps",
          text = "Your imps hurl a Fel Firebolt every 1.5 sec." },
        { name = "Empowered Legion",
          text = "Demonic Empowerment calls 3 imps, and the legion throws twice as fast for 6 sec." },
      },
      builds = {
        { name = "The Warband", mods = { "Felguard Vanguard", "Felguard's Arrival", "Empowered Legion" },
          text = "Felguards on the field the whole fight." },
        { name = "The Brand", mods = { "Infernal Brand", "Violent Implosion", "Demonic Pact" },
          text = "Immolate calls them, Soul Fire spends them hard." },
        { name = "The Swarm", mods = { "Felguard Vanguard", "Wide Implosion", "Demonic Pact" },
          text = "For packs: the implosion spills over every enemy." },
      },
    },
    { id = 75,
      name = "Rune of the Penitent Flame",
      role = "Ranged DPS (Priest, Holy)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_PenitentFlame",
      keywords = "priest holy smite holy fire penance mind blast shadow word: pain penitent flame fervor " ..
          "absolution judgement light",
      slots = { "Fervor", "Absolution", "Radiance" },
      builtFrom = "Smite on your Holy Fire target",
      spentWith = "Holy Fire",
      resource = "Fervor, up to 5",
      core = "Holy Fire lights the Penitent Flame on its enemy for 12 sec (one Flame: Holy Fire on another enemy " ..
          "moves it). Each Smite that hits the Penitent enemy adds a Fervor (up to 5) and renews the Flame. Every " ..
          "second the Flame burns its enemy for 4% of your spell power, and 4% more for each Fervor, as Holy " ..
          "damage. Holy Fire on the Penitent enemy absolves it before lighting it again: 50% of your spell power " ..
          "plus 40% for each Fervor as Holy damage to it, and 25% of that to up to 4 other enemies within 8 " ..
          "yards. Each bolt of Penance on the Penitent enemy adds a Fervor.",
      loop = "Holy Fire, four Smites, Holy Fire again.",
      mods = {
        { name = "Zealous Fire",
          text = "A critical Smite on the Penitent enemy adds 2 Fervor." },
        { name = "Deep Penitence",
          text = "The Flame holds 8 Fervor." },
        { name = "Mind's Fervor",
          text = "Mind Blast on the Penitent enemy adds 2 Fervor." },
        { name = "Painful Penitence",
          text = "Your Shadow Word: Pain's ticks on the Penitent enemy each add a Fervor." },
        { name = "Sacred Kindling",
          text = "Holy Fire's own burn on the Penitent enemy adds a Fervor every 2 sec." },
        { name = "Wrath of the Light",
          text = "The absolution deals 35% more to the Penitent enemy." },
        { name = "Spreading Penance",
          text = "The absolution strikes the other enemies for 60% of it instead of 25%." },
        { name = "Lingering Zeal",
          text = "An absolution leaves 2 Fervor in the new Flame." },
        { name = "Kindled Censer",
          text = "Holy Fire's cooldown is 4 sec shorter." },
        { name = "Lashing Penance",
          text = "Penance on the Penitent enemy absolves it at 50% as it ends, keeping its Fervor." },
        { name = "Searing Brand",
          text = "The Flame burns 50% hotter." },
        { name = "Smoldering Penance",
          text = "Every enemy the absolution strikes burns for 35% more of its damage over 6 sec." },
        { name = "Sacred Fire",
          text = "Smite and Holy Fire deal 20% more to the Penitent enemy." },
        { name = "Surging Flame",
          text = "A critical Smite on the Penitent enemy makes your next Smite instant." },
        { name = "Martyr's Mark",
          text = "An absolution marks its enemy: it takes 10% more of your Holy damage for 10 sec." },
      },
      builds = {
        { name = "The Zealot", mods = { "Zealous Fire", "Wrath of the Light", "Searing Brand" },
          text = "Crit, fan, absolve: one enemy, hard." },
        { name = "The Censer", mods = { "Sacred Kindling", "Spreading Penance", "Smoldering Penance" },
          text = "Holy Fire fans itself; every absolution burns the pack." },
        { name = "The Penitent", mods = { "Painful Penitence", "Lashing Penance", "Martyr's Mark" },
          text = "For the priest who rolled Penance: two absolutions a cycle." },
      },
    },
    { id = 79,
      name = "Rune of the Soul Harvest",
      role = "Ranged DPS (Warlock, Affliction)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_SoulHarvest",
      keywords = "warlock affliction corruption unstable affliction drain soul drain life haunt shadow bolt curse " ..
          "of agony soul fragments harvest reap shadow",
      slots = { "Harvest", "Reaping", "Soulbound" },
      builtFrom = "Your Corruption and Unstable Affliction ticking",
      spentWith = "Drain Soul",
      resource = "Soul Fragments, up to 10",
      core = "Every tick of your Corruption or Unstable Affliction on any enemy harvests a Soul Fragment: a wisp " ..
          "flies from it to you. You hold up to 10. Each tick of your Drain Soul reaps up to 4 of them: each one " ..
          "a Soul Reap on Drain Soul's target, 31% of your spell power as Shadow damage, and 15% of that to up to " ..
          "4 other enemies within 8 yards of it. Haunt harvests 2 Fragments as it lands.",
      loop = "Corruption and Unstable Affliction up, then Drain Soul; break the channel to renew a DoT.",
      mods = {
        { name = "Bountiful Harvest",
          text = "Your Corruption's ticks harvest 2 Fragments." },
        { name = "Agonized Souls",
          text = "Every other tick of your Curse of Agony harvests a Fragment." },
        { name = "Siphoning Harvest",
          text = "Your Drain Life's ticks harvest 2 Fragments." },
        { name = "Unstable Harvest",
          text = "Your Unstable Affliction's ticks harvest 2 Fragments." },
        { name = "Haunted Harvest",
          text = "Haunt harvests 5 Fragments (not 2)." },
        { name = "Ravenous Reaping",
          text = "Your Soul Reaps deal 30% more." },
        { name = "Soul Rend",
          text = "The reap strikes the other enemies for 45% of its damage instead of 15%." },
        { name = "Final Harvest",
          text = "Your Soul Reaps deal twice as much to an enemy below 35% health." },
        { name = "Haunting Reap",
          text = "Haunt reaps every Fragment you hold (instead of harvesting), each 30% stronger." },
        { name = "Shadow Reaping",
          text = "Shadow Bolt also reaps up to 2 Fragments." },
        { name = "Gathered Souls",
          text = "Each Fragment you reap raises your Shadow damage by 1% for 12 sec (10% at most)." },
        { name = "Soul Echo",
          text = "Each reap strikes again 2 sec later for 35% of its damage." },
        { name = "Wailing Souls",
          text = "Every 5th Fragment you reap wails: 30% of your spell power as Shadow damage to up to 5 enemies " ..
              "within 10 yards of the target." },
        { name = "Tormented Souls",
          text = "Each reap's target burns for 30% more of its damage over 6 sec." },
        { name = "Soul Trance",
          text = "Every 3 Fragments you reap make your next Shadow Bolt instant and 50% stronger." },
      },
      builds = {
        { name = "The Reaper", mods = { "Bountiful Harvest", "Final Harvest", "Soul Echo" },
          text = "Corruption sows twice, the reaps echo, and they double at the end." },
        { name = "The Wailing Field", mods = { "Bountiful Harvest", "Soul Rend", "Wailing Souls" },
          text = "Every reap tearing through the pack, and its wails." },
        { name = "The Agony", mods = { "Agonized Souls", "Ravenous Reaping", "Tormented Souls" },
          text = "Three curses sowing, every reap burning on." },
      },
    },
    { id = 80,
      name = "Rune of the Fel Barrage",
      role = "Ranged DPS (Demon Hunter, ranged Havoc)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_FelBarrage",
      keywords = "demon hunter havoc ranged throw glaive eye beam fel barrage fel glaive bolt overcharge fel rush " ..
          "vengeful retreat metamorphosis shadow artillery",
      slots = { "Glaives", "Barrage", "Overcharge" },
      builtFrom = "Throw Glaive",
      spentWith = "Eye Beam",
      resource = "Fel Glaives, up to 4",
      core = "Throw Glaive's cooldown is 3 sec, and its glaive stays over its first target as a Fel Glaive for 8 " ..
          "sec; you keep up to 4. Every second each fires a fel bolt down at its enemy: 4.3% of your attack " ..
          "power as Shadow damage to it and half of that to up to 4 other enemies within 6 yards; each bolt " ..
          "gives you 1 Rage. Eye Beam overcharges them: while you channel it each fires every 0.25 sec, and each " ..
          "is renewed. Fel Barrage overcharges them too while it lasts.",
      loop = "Throw Glaive whenever it is ready, Eye Beam once four glaives hang.",
      mods = {
        { name = "Lingering Glaives",
          text = "Your Fel Glaives hover 10 sec." },
        { name = "Glaive Legion",
          text = "Throw Glaive's cooldown is 2.5 sec (not 3)." },
        { name = "Ricochet Glaives",
          text = "Throw Glaive's ricochet target gets a Fel Glaive too, and you keep up to 5." },
        { name = "Demonic Glaives",
          text = "During Metamorphosis your Fel Glaives fire twice as fast." },
        { name = "Vengeful Glaives",
          text = "Vengeful Retreat leaves 2 Fel Glaives over your target." },
        { name = "Fel Bombardment",
          text = "The bolts strike the enemies around for 75% of their damage instead of half." },
        { name = "Searing Bolts",
          text = "Each bolt's enemy burns for 25% more of its damage over 4 sec." },
        { name = "Focused Fire",
          text = "A bolt on an enemy with no other enemy within 6 yards deals 30% more." },
        { name = "Volatile Glaives",
          text = "A Fel Glaive that runs its course bursts: 15% of your attack power as Shadow damage to every " ..
              "enemy within 8 yards." },
        { name = "Searing Gaze",
          text = "Eye Beam's ticks deal 8% of your attack power more." },
        { name = "Lasting Overcharge",
          text = "The overcharge lasts 2 sec past the channel." },
        { name = "Chaos Gaze",
          text = "Eye Beam's cooldown is 20 sec." },
        { name = "Barrage Glaives",
          text = "Fel Barrage throws a Fel Glaive at up to 3 enemies within 30 yards." },
        { name = "Momentum",
          text = "After Fel Rush your bolts deal 30% more for 5 sec." },
        { name = "Burning Gaze",
          text = "Enemies your Eye Beam strikes take 20% more from your Fel Glaives for 8 sec." },
      },
      builds = {
        { name = "The Storm of Blades", mods = { "Ricochet Glaives", "Fel Bombardment", "Lasting Overcharge" },
          text = "Five glaives over the pack, every bolt bursting wide." },
        { name = "The Siege Engine", mods = { "Demonic Glaives", "Volatile Glaives", "Chaos Gaze" },
          text = "Eye Beam every 20 sec, every glaive ending in a blast." },
        { name = "The Executioner's Eye", mods = { "Glaive Legion", "Focused Fire", "Lasting Overcharge" },
          text = "Throw on cooldown, every glaive on the one enemy." },
      },
    },
    { id = 81,
      name = "Rune of the Spellblade",
      role = "Melee DPS (any caster's spell on a blade)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_Spellblade",
      keywords = "spellblade battlemage melee bind spell school bound spell spellstrike spellbound stacks stored " ..
          "casting attuned spellsteel unleashed spell sigil sigil of chains frost nova death grip spellcatch " ..
          "interrupt spellstorm whirlwind blade dance divine storm mirror image twin bind fused fire frost arcane " ..
          "nature shadow holy",
      slots = { "Steel", "Spell", "Bond" },
      builtFrom = "Your melee abilities",
      spentWith = "Your Bound Spell",
      resource = "Spellbound stacks, up to 15",
      core = "Bind Spell School (30 sec cooldown) binds one of your damage spells, of any school (Fire, Frost, " ..
          "Arcane, Nature, Shadow, Holy), to your weapons: your Bound Spell. Every melee hit that lands deals a " ..
          "Spellstrike of its school, 42% of your blade power (that school's spell power, or half your attack " ..
          "power if higher). Each melee ability that lands adds a Spellbound stack (up to 15, for 20 sec). Each " ..
          "stack stores 0.5 sec of casting (0.75 sec at 10 or more): the Bound Spell's cast is cut by what is " ..
          "stored and spends the stacks it used (Frostbolt costs 5 for an instant cast), dealing 35% of your blade " ..
          "power more for each stack it spends. An instant or channeled Bound Spell spends 2 for 40% more damage. " ..
          "At 5 stacks you are Attuned (your Spellstrikes gain their " ..
          "school's effect: Fire burns, Frost slows, Arcane criticals add a stack, Nature arcs, Shadow and Holy " ..
          "heal); at 10, Spellsteel (Spellstrikes deal 50% more); at 15, Unleashed: your next Bound Spell is " ..
          "instant and free, deals 100% more and bursts off your weapons for 250% of your blade power. Your other " ..
          "spells and abilities of the Bound Spell's school deal 25% more (Frostbolt bound: Frost Strike, Howling " ..
          "Blast and Frost Fever).",
      extras = {
        { ability = "Sigil of Chains", text = "Becomes Spell Sigil (a blue and purple sigil): every enemy it pulls " ..
            "is Sigil-bound for 10 sec, and every Bound Spell that spends stacks also strikes each of them." },
        { ability = "Frost Nova", text = "Enemies it roots are Sigil-bound for 6 sec." },
        { ability = "Death Grip", text = "Its target is Sigil-bound for 6 sec." },
        { ability = "Kick", also = { "Pummel", "Shield Bash", "Mind Freeze", "Counterspell", "Wind Shear" },
          text = "Spellcatch: an interrupt that stops a cast gives 5 stacks (Kick, Pummel, Shield Bash, Mind " ..
            "Freeze, Counterspell or Wind Shear)." },
        { ability = "Whirlwind", also = { "Blade Dance", "Divine Storm" },
          text = "Spellstorm: Whirlwind, Blade Dance and Divine Storm's Spellstrikes deal 50% more, and a spin " ..
            "that hits 3 or more enemies adds 2 stacks." },
        { ability = "Mirror Image", text = "Spellblade Images: while they last, each Bound Spell you spend stacks " ..
            "on is cast again by every image at 25%." },
      },
      loop = "Bind a spell; swing and use your melee abilities; spend the stacks on instant Bound Spells, or hold " ..
          "to 10 for Spellsteel and 15 for Unleashed. Spell Sigil the pack before you spend.",
      mods = {
        { name = "Critical Edge",
          text = "A critical melee ability adds 2 stacks." },
        { name = "Flurry",
          text = "Your auto attacks have a 30% chance to add a stack." },
        { name = "Blinkstep",
          text = "Your movement abilities (Blink, Charge, Intercept, Shadowstep, Fel Rush) add 3 stacks." },
        { name = "Tempered Store",
          text = "Each stack stores 1 sec of casting (1.25 sec at 10 or more)." },
        { name = "Lingering Charge",
          text = "Your stacks last 40 sec; Unleashed leaves you 3." },
        { name = "Steelcaster",
          text = "A Bound Spell that spends stacks deals 100% of your attack power more. The bonus grows with " ..
              "the spell's own multipliers (Unleashed: doubled)." },
        { name = "Spell Echo",
          text = "Unleashed casts your Bound Spell again 1 sec later, at 50%." },
        { name = "Rebind",
          text = "Unleashed resets Bind Spell School; binding another school gives 2 stacks." },
        { name = "Spellcleave",
          text = "Your Spellstrikes also hit up to 2 more enemies within 8 yards for 20%." },
        { name = "Spellweaver",
          text = "A Bound Spell that spends stacks deals damage as if your spell power were 75% higher. The " ..
              "bonus grows with the spell's own multipliers (Unleashed: doubled)." },
        { name = "Battle Tempo",
          text = "After a Bound Spell cast from the store, your swings are 20% faster for 6 sec." },
        { name = "Spellsurge",
          text = "Each stack spent makes your Spellstrikes 4% stronger for 10 sec (40% at most)." },
        { name = "Elemental Rhythm",
          text = "Unleashed in another school than your last Unleashed deals 30% more." },
        { name = "Warding Steel",
          text = "Unleashed shields you for 30% of its damage for 10 sec." },
        { name = "Siphoning Edge",
          text = "Your Spellstrikes heal you for 10% of their damage." },
      },
      builds = {
        { name = "The Weaver", mods = { "Critical Edge", "Steelcaster", "Battle Tempo" },
          text = "Spend as you go: an instant spell between every few blows." },
        { name = "The Reservoir", mods = { "Lingering Charge", "Spell Echo", "Warding Steel" },
          text = "Hold the store to 15 and let it all go twice." },
        { name = "The Spellsword", mods = { "Tempered Store", "Spellweaver", "Elemental Rhythm" },
          text = "For a Hero rich in spell power: long casts made instant, Unleashed in a new school each time." },
      },
    },
    { id = 67,
      name = "Rune of the Venomweaver",
      role = "Melee DPS (Rogue, Assassination)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_Venomweaver",
      keywords = "rogue assassination poison poisons toxin venom envenom mutilate instant deadly wound crippling " ..
          "mind-numbing shiv fan of knives venom burst poison bomb lethal dosage assassin's edge garrote rupture " ..
          "cold blood hunger for blood cloud",
      slots = { "Venom", "Burst", "Recovery" },
      builtFrom = "Your poisons and Mutilate (Toxin)",
      spentWith = "Envenom (the Toxin Burst)",
      resource = "Toxin on the enemy, up to 12",
      core = "Each of your poisons that lands on an enemy (an Instant Poison hit, a Deadly Poison dose, a Wound " ..
          "Poison) and each Mutilate adds a Toxin to it, up to 12: coat your weapons. Envenom bursts the Toxin on " ..
          "its target: a Toxin Burst of 31% of your attack power for each Toxin as Nature damage, and 3 Energy " ..
          "back for each. A Venom Cloud rises where it stood for 3 sec; as it settles it coats every other enemy " ..
          "within 8 yards with a dose of your Deadly Poison. Envenom also bursts the Toxin of every other enemy " ..
          "within 8 yards at 10%. Garrote's ticks add a Toxin each, and Envenom on an enemy with your Rupture " ..
          "bursts it 10% more. The rune teaches: Venom Burst in Fan of Knives' place (50 Energy: every enemy " ..
          "within 10 yards takes 10% of your attack power as Nature damage, 2 Toxin and your weapons' poisons); " ..
          "Poison Bomb (35 Energy, 15 sec: thrown at a spot within 20 yards, a cloud of 8 yards for 6 sec, each " ..
          "second 16% of your attack power as Nature damage and a Toxin to every enemy in it); Lethal Dosage (10 " ..
          "Energy, 45 sec, melee: the target's Toxin doubled and your Deadly Poison on it set to 5 doses); and, if " ..
          "you know Hunger for Blood, Assassin's Edge in its place (15 Energy, 1 min: for 10 sec each of your " ..
          "Rogue abilities applies every poison you can use, each adding Toxin). Envenom works on an enemy with " ..
          "any of your poisons, Toxin too. A weapon can hold a poison and a Shaman's imbue (Windfury, " ..
          "Flametongue ...) at once.",
      loop = "Coat your weapons (Instant and Deadly Poison), Mutilate, Mutilate, Envenom: the burst gives your " ..
          "Energy back, the cloud poisons the pack. Poison Bomb when it is ready, Lethal Dosage before a big " ..
          "Envenom, Venom Burst between the Mutilates on a pack.",
      spells = {
        ["Fan of Knives"] = "Becomes Venom Burst.",
        ["Hunger for Blood"] = "Becomes Assassin's Edge.",
        ["Garrote"] = "Each tick adds a Toxin to its enemy.",
        ["Rupture"] = "Envenom on an enemy bleeding from your Rupture bursts its Toxin 10% more.",
      },
      mods = {
        { name = "Virulent Coating",
          text = "Each Deadly Poison dose adds 2 Toxin." },
        { name = "Mutilating Venom",
          text = "Mutilate adds 2 Toxin (one for each hand)." },
        { name = "Shivved Venom",
          text = "Shiv adds 5 Toxin." },
        { name = "Seeping Venom",
          text = "Your Deadly Poison's ticks each add a Toxin." },
        { name = "Cruel Venom",
          text = "Each Toxin on an enemy raises your Nature damage to it by 1.5%." },
        { name = "Lethal Dose",
          text = "The Toxin Burst deals 15% more." },
        { name = "Clinging Cloud",
          text = "The Venom Cloud coats its own target too." },
        { name = "Pandemic",
          text = "Half the Toxin you burst (rounded down) jumps to every other enemy in the cloud." },
        { name = "Spreading Venom",
          text = "Envenom bursts the other enemies' Toxin at 25% instead of 10%." },
        { name = "Hungering Venom",
          text = "While Assassin's Edge is on you, the Toxin Burst deals 100% more." },
        { name = "Venom Rush",
          text = "The burst gives 5 Energy back for each Toxin instead of 3." },
        { name = "Leeching Venom",
          text = "The burst heals you for 10% of its damage." },
        { name = "Relentless Venom",
          text = "The burst leaves a combo point on its target for each 6 Toxin." },
        { name = "Cold Venom",
          text = "Each burst takes 15 sec off Cold Blood's cooldown; Envenom under Cold Blood bursts the Toxin " ..
              "100% more." },
        { name = "Envenomed Blades",
          text = "After a burst, your poisons have a 15% higher chance to apply for 6 sec." },
      },
      builds = {
        { name = "The Toxicologist", mods = { "Seeping Venom", "Lethal Dose", "Envenomed Blades" },
          text = "Every dose, every tick, more Toxin; one big burst." },
        { name = "The Plague Doctor", mods = { "Virulent Coating", "Pandemic", "Venom Rush" },
          text = "The cloud carries it to the whole pack." },
        { name = "The Cutthroat", mods = { "Shivved Venom", "Hungering Venom", "Cold Venom" },
          text = "Shiv, the Edge, and a cold Envenom." },
      },
    },
    { id = 68,
      name = "Rune of the Nightmantle",
      role = "Melee DPS (Rogue, Subtlety)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_Nightmantle",
      keywords = "rogue subtlety shadow shade clone mirror ambush backstab hemorrhage eviscerate stealth vanish " ..
          "shadowstep shadow dance premeditation rupture nightmantle",
      slots = { "Shade", "Clone", "Mantle" },
      builtFrom = "Backstab and Hemorrhage (Shades)",
      spentWith = "Shadow Ambush (Shadow Clones)",
      resource = "Shades, 1-5",
      core = "Ambush becomes Shadow Ambush: your Ambush (its damage, talents and combo points) on your target, in " ..
          "or out of stealth, for 40 Energy and 3 Shades (none in Stealth, Vanish or Shadow Dance). Backstab " ..
          "(2 Shades) and Hemorrhage (1) gather Shades on you, up to 5. Each Ambush calls a Shadow Clone behind " ..
          "its target for 8 sec, 3 at most: the clone mirrors the Ambush for 240% of its damage, then mirrors " ..
          "your swings, Backstabs, Hemorrhages and Eviscerates on that enemy for 85% of theirs. Each clone " ..
          "strike also cuts up to 2 other enemies within 5 yards for 25%. An Ambush from Stealth or Vanish calls " ..
          "two clones; Shadowstep gathers 2 Shades, and your clones step with you.",
      loop = "Open with Shadow Ambush from stealth (two clones), Backstab and Hemorrhage for Shades, Shadow " ..
          "Ambush every 3, Eviscerate with the points, and keep striking while the clones stand.",
      mods = {
        { name = "Deep Shadows",
          text = "You hold up to 8 Shades, and they last 60 sec." },
        { name = "Quick Shades",
          text = "Backstab gathers 3 Shades." },
        { name = "Bleeding Shades",
          text = "Your Rupture's ticks each gather a Shade." },
        { name = "Stepping Shades",
          text = "Shadowstep makes your next Shadow Ambush cost no Shades." },
        { name = "Unseen Blade",
          text = "Backstab no longer needs you behind your target, but costs 75 Energy." },
        { name = "Twin Shadows",
          text = "Each Ambush calls two clones, each for 6 sec." },
        { name = "Lasting Clones",
          text = "Clones stay 11 sec." },
        { name = "Mirror Edge",
          text = "Clones mirror your swings, Backstabs and Hemorrhages for 130% instead of 85%." },
        { name = "Umbral Sweep",
          text = "A clone's strikes cut up to 4 other enemies for 35% instead of 2 for 25%." },
        { name = "Dance of Shadows",
          text = "Shadow Dance lasts 2 sec longer, and its Shadow Ambushes call two clones." },
        { name = "Shadow's Fuel",
          text = "Each clone called gives you 7 Energy." },
        { name = "Night's Edge",
          text = "Ambush deals 40% more (its clone's mirror with it)." },
        { name = "Fading Strike",
          text = "Each clone that fades takes 30 sec off Vanish's cooldown." },
        { name = "Clone's Gift",
          text = "Each clone that fades leaves you a Shade." },
        { name = "Executioner's Shade",
          text = "Clones mirror your Eviscerate for 200% instead of 85%." },
      },
      builds = {
        { name = "The Mirror Hall", mods = { "Quick Shades", "Lasting Clones", "Clone's Gift" },
          text = "Ambush after Ambush, the clones never leave." },
        { name = "The Umbral Host", mods = { "Unseen Blade", "Umbral Sweep", "Clone's Gift" },
          text = "Every clone cuts through the pack." },
        { name = "The Night Dancer", mods = { "Deep Shadows", "Dance of Shadows", "Night's Edge" },
          text = "Bank the Shades, then dance them away." },
      },
    },
    { id = 69,
      name = "Rune of the Tempest of Steel",
      role = "Melee DPS (Warrior)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_TempestOfSteel",
      keywords = "warrior arms fury whirlwind cleave heroic strike cyclone tempest steel storm whip thunder clap " ..
          "sweeping strikes bladestorm death wish sunder armor rend execute",
      slots = { "Gale", "Edge", "Wind" },
      builtFrom = "Whirlwind (Steel Cyclones)",
      spentWith = "Heroic Strike and Cleave (whips)",
      resource = "Steel Cyclones, up to 2",
      core = "Whirlwind sets a Steel Cyclone spinning at its target for 8 sec (2 at most: a third takes the " ..
          "oldest's place). It drifts through the pack, from enemy to enemy, and every second cuts every enemy " ..
          "within 5 yards of it for 34% of your attack power as Physical damage. Heroic Strike and Cleave whip " ..
          "your cyclones: each one's next cut deals 100% more (a cyclone holds 2 whips). The cuts grow with your " ..
          "Physical damage bonuses. In Bladestorm your cyclones circle you and cut twice a second; Thunder Clap " ..
          "pulls them to you and whips them; in Sweeping Strikes, Whirlwind sets two spinning.",
      loop = "Whirlwind on cooldown, Cleave (Heroic Strike on one enemy) with the Rage left: the cyclones do the " ..
          "rest.",
      mods = {
        { name = "Long Gale",
          text = "Cyclones spin 10 sec." },
        { name = "Wide Gale",
          text = "Cyclones cut enemies within 8 yards." },
        { name = "Twin Gale",
          text = "Whirlwind sets two cyclones spinning, each cutting for 55%." },
        { name = "Rending Gale",
          text = "Cuts deal 25% more to enemies bleeding from your Rend." },
        { name = "Mortal Gale",
          text = "Mortal Strike and Bloodthirst whip your cyclones twice." },
        { name = "Honed Steel",
          text = "Cuts deal 25% more." },
        { name = "Bleeding Steel",
          text = "Cuts make their enemies bleed for 40% of the cut over 6 sec." },
        { name = "Gathering Storm",
          text = "Each cut makes its cyclone's next 8% stronger, up to 56%." },
        { name = "Sunder Steel",
          text = "Each cut lays a Sunder Armor on its enemy, and cuts deal 4% more for each one there." },
        { name = "Executing Steel",
          text = "Cuts deal 60% more to enemies below 35% health." },
        { name = "Storm Rage",
          text = "Each enemy a cut finds gives you 1 Rage, 3 a second at most." },
        { name = "Steel Wind",
          text = "A cyclone fading heals you for 2% of your maximum health." },
        { name = "Ceaseless Whirl",
          text = "Each whip takes 1 sec off Whirlwind's cooldown." },
        { name = "Bladestorm's Eye",
          text = "Each cyclone set spinning takes 3 sec off Bladestorm's cooldown." },
        { name = "Death Wind",
          text = "While Death Wish is on you, your cyclones cut 50% faster." },
      },
      builds = {
        { name = "The Hurricane", mods = { "Long Gale", "Honed Steel", "Death Wind" },
          text = "One cyclone always up, and it bites." },
        { name = "The Maelstrom", mods = { "Wide Gale", "Sunder Steel", "Ceaseless Whirl" },
          text = "Wide storms, sundered packs, Whirlwind again." },
        { name = "The Bladewind", mods = { "Twin Gale", "Bleeding Steel", "Bladestorm's Eye" },
          text = "Two storms and a Bladestorm in the middle." },
      },
    },
    { id = 76,
      name = "Rune of the Exorcist",
      role = "Ranged DPS (Paladin, Holy)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_Exorcist",
      keywords = "paladin holy exorcism judgement holy wrath consecration holy shock hammer of wrath hallowed " ..
          "ground sanctity detonation ranged aoe exorcist",
      slots = { "Hallowing", "Detonation", "Aftermath" },
      builtFrom = "Exorcism into the Hallowed Ground",
      spentWith = "Judgement or Holy Wrath",
      resource = "Sanctity, up to 5",
      core = "Exorcism has no cooldown, and hallows the ground about its target: a Hallowed Ground 8 yards " ..
          "across for 12 sec, renewed by each Exorcism into it (one at a time: an Exorcism outside it moves it " ..
          "there, its Sanctity with it). Each Exorcism into the ground adds a Sanctity (up to 5); Holy Shock and " ..
          "Hammer of Wrath there add one too. Judgement on an enemy in the ground, or Holy Wrath wherever you are, " ..
          "detonates it: every enemy in it takes 30% of your spell power as Holy damage for each Sanctity, and the " ..
          "Judgement's target 50% more; Holy Wrath counts each Sanctity 1.5 times. The Sanctity is spent. While " ..
          "your Consecration lasts it also burns the Hallowed Ground: 5% of your spell power as Holy damage each " ..
          "second to every enemy in it. Your Judgements reach 30 yards.",
      loop = "Exorcism, Exorcism, Exorcism; Judgement at 4 or more Sanctity; Holy Wrath when it is ready; " ..
          "Consecration and Holy Shock on cooldown.",
      mods = {
        { name = "Deep Sanctity",
          text = "Sanctity gathers up to 8." },
        { name = "Searing Exorcism",
          text = "Exorcism also strikes every other enemy in the ground for 50% of its damage." },
        { name = "Divine Fervor",
          text = "A critical Exorcism adds 3 Sanctity." },
        { name = "Shocking Hallow",
          text = "Holy Shock into the ground adds 3 Sanctity and strikes every other enemy in it for 50% of its " ..
              "damage." },
        { name = "Sanctified Consecration",
          text = "Your Consecration burns the ground 50% harder and adds a Sanctity every 2 sec." },
        { name = "Exorcist's Wrath",
          text = "The detonation deals 30% more." },
        { name = "Lingering Sanctity",
          text = "A detonation leaves 3 Sanctity behind." },
        { name = "Hastened Judgement",
          text = "A detonation takes 4 sec off Judgement's cooldown." },
        { name = "Wrath Unleashed",
          text = "Holy Wrath's cooldown is 15 sec shorter, and its detonation counts each Sanctity twice." },
        { name = "Judged",
          text = "The Judgement's target takes 150% more from the detonation (not 50%)." },
        { name = "Purging Flames",
          text = "Every enemy the detonation strikes burns for 30% of it over 6 sec." },
        { name = "Sanctified Wrath",
          text = "Each Sanctity a detonation spends raises your Holy damage by 3% for 10 sec (15% at most)." },
        { name = "Censure",
          text = "Enemies the detonation strikes take 15% more Holy damage from you for 8 sec." },
        { name = "Hallowed Echo",
          text = "2 sec after a detonation, it strikes every enemy it struck again for 30%." },
        { name = "Zealous Exorcism",
          text = "After a detonation, your next 2 Exorcisms add 2 Sanctity each." },
      },
      builds = {
        { name = "The Purifier", mods = { "Sanctified Consecration", "Exorcist's Wrath", "Purging Flames" },
          text = "Consecrate the hallowed ground, burst it, let it burn." },
        { name = "The Inquisitor", mods = { "Shocking Hallow", "Judged", "Hallowed Echo" },
          text = "Holy Shock fills it, Judgement breaks it on one enemy twice." },
        { name = "The Wrathful", mods = { "Searing Exorcism", "Wrath Unleashed", "Zealous Exorcism" },
          text = "Exorcisms that sear the pack, Holy Wrath every 15 sec." },
      },
    },
    { id = 77,
      name = "Rune of the Deathcaller",
      role = "Ranged DPS (Death Knight)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_Deathcaller",
      keywords = "death knight death coil icy touch howling blast frost fever blood plague rotting plague blood " ..
          "strike scourge strike diseases wraith wraiths ricochet horn of winter death and decay ranged single " ..
          "target deathcaller",
      slots = { "Wraiths", "Ricochet", "Deathcall" },
      builtFrom = "Your diseases' ticks",
      spentWith = "Death Coil",
      resource = "Wraiths, up to 5",
      core = "Spell power drives your Death Knight spells: for Death Coil, Icy Touch, Howling Blast, Death and " ..
          "Decay and your diseases, each point of spell power counts as 3.5 attack power (when that is more than " ..
          "your own). Blood Strike infects its target with Blood Plague, and Plague Strike (in place of its Blood " ..
          "Plague) and Scourge Strike with Rotting Plague (Shadow damage every 3 sec for 15 sec). Each tick of your diseases gives 5 Runic Power and raises a " ..
          "Wraith at your side: Frost Fever a Frost Wraith, Blood Plague and Rotting Plague a Shadow Wraith (up " ..
          "to 5; each fades after 30 sec). Icy Touch raises a Frost Wraith, and Howling Blast one for each enemy " ..
          "it strikes with your Frost Fever (3 at most). Death Coil infects its target with Blood Plague when it " ..
          "has none, and 30% of the time readies a spent rune as a Death rune. Each Death Coil hurls your oldest " ..
          "Wraith with it, a great coil of frost or shadow: the Wraith strikes the coil's target for 50% of the " ..
          "coil's damage as Frost or Shadow damage, then ricochets to another enemy within 15 yards for 25% of " ..
          "that, leaving its disease there.",
      loop = "Icy Touch, Blood Strike and Plague Strike keeping all three diseases up; Death Coil with your Runic " ..
          "Power whenever a Wraith waits; Horn of Winter on cooldown; Death and Decay on a pack.",
      mods = {
        { name = "Hungering Dead",
          text = "A critical Death Coil's Wraith strikes twice." },
        { name = "Plague Wraiths",
          text = "Shadow Wraiths strike 15% harder and burst on their enemy: 12% of the strike to every other " ..
              "enemy within 8 yards." },
        { name = "Restless Dead",
          text = "Wraiths waiting at your side strike your target every 4 sec, each for 22% of a hurled Wraith's " ..
              "strike." },
        { name = "Horn of the Dead",
          text = "Horn of Winter sends every Wraith at your side at your target (72% of a hurled Wraith's strike " ..
              "each), without spending them." },
        { name = "Frozen Wraiths",
          text = "Frost Wraiths strike 40% harder." },
        { name = "Long Ricochet",
          text = "The Wraith ricochets to 2 other enemies (not 1), each for 40% (not 25%)." },
        { name = "Rebound",
          text = "After its ricochet the Wraith rebounds onto the coil's target for 25% of its strike." },
        { name = "Reaper's Coil",
          text = "Wraiths strike 60% harder at enemies under 35% health." },
        { name = "Festering Coil",
          text = "Wraiths strike 12% harder at their enemy for each of your diseases on it." },
        { name = "Decaying Ricochet",
          text = "Wraiths strike 60% harder at enemies in your Death and Decay." },
        { name = "Bitter Frost",
          text = "A Frost Wraith's strike leaves 30% of it again as Frost damage over 6 sec." },
        { name = "Soul Harvest",
          text = "Each Wraith's strike raises your Frost and Shadow damage by 2% for 10 sec (10% at most)." },
        { name = "Wraith Bomb",
          text = "Every fifth Wraith you hurl bursts on its target: 51% of a hurled Wraith's strike as Shadow " ..
              "damage to every enemy within 8 yards." },
        { name = "Necrotic Mark",
          text = "Enemies a Wraith strikes take 10% more Frost and Shadow damage from you for 8 sec." },
        { name = "Legion of the Dead",
          text = "Death and Decay calls every Wraith at your side down on it: each strikes every enemy in it for " ..
              "51% of a hurled Wraith's strike (not spent)." },
      },
      builds = {
        { name = "The Frost Lich", mods = { "Frozen Wraiths", "Rebound", "Bitter Frost" },
          text = "Frost Wraiths that bite twice and keep biting." },
        { name = "The Plaguelord", mods = { "Restless Dead", "Festering Coil", "Soul Harvest" },
          text = "Both diseases up, the Wraiths never idle." },
        { name = "The Bonecaller", mods = { "Plague Wraiths", "Long Ricochet", "Wraith Bomb" },
          text = "Wraiths that leap the pack and burst in it." },
      },
    },
    { id = 78,
      name = "Rune of the Thornstorm",
      role = "Ranged DPS (Druid, nature)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_Thornstorm",
      keywords = "druid balance nature moonfire insect swarm hurricane thorns typhoon spread thorn storm pull aoe " ..
          "thornstorm",
      slots = { "Thorns", "Storm", "Bramble" },
      builtFrom = "Moonfire's and Insect Swarm's ticks",
      spentWith = "Hurricane",
      resource = "Thorns, up to 5 an enemy",
      core = "Each tick of your Insect Swarm plants a Thorn in its enemy, each tick of your Moonfire 2 (up to 5 an " ..
          "enemy). Your Insect Swarm spreads: each of its ticks also lays it, for the time it has left, on the " ..
          "nearest enemy within 10 yards that lacks it. Hurricane tears the Thorns out: each of its ticks tears " ..
          "every Thorn from the enemies it strikes, 25% of your spell power as Nature damage for each. Its first " ..
          "tick pulls the enemies within 15 yards of its middle in toward it (not players or bosses).",
      loop = "Moonfire and Insect Swarm on one enemy, then Hurricane over the pack; renew the two when they end.",
      mods = {
        { name = "Moonthorn",
          text = "Your Moonfire's ticks plant 3 Thorns (not 2)." },
        { name = "Swarming Thorns",
          text = "Your Insect Swarm's ticks plant 2 Thorns in the enemy you cast it on (its spread copies 1)." },
        { name = "Into the Thicket",
          text = "Hurricane's first tick plants 2 Thorns in every enemy it pulls in." },
        { name = "Briar Ward",
          text = "While your Thorns is on you, the torn Thorns deal 25% more." },
        { name = "Thorned Typhoon",
          text = "Typhoon plants 3 Thorns in every enemy it strikes." },
        { name = "Raging Storm",
          text = "The torn Thorns deal 30% more." },
        { name = "Gale of Thorns",
          text = "Hurricane's own ticks deal 80% more to enemies carrying Thorns." },
        { name = "Gathering Storm",
          text = "Each tick of a Hurricane strikes 5% harder than the last (its own damage and the Thorns it " ..
              "tears)." },
        { name = "Cyclone of Thorns",
          text = "Each tick's torn Thorns also strike one other enemy within 10 yards for 50%." },
        { name = "Barbed Gale",
          text = "A Hurricane's first tick tears the Thorns twice." },
        { name = "Festering Thorns",
          text = "Enemies the torn Thorns strike take 10% more Nature damage from you for 8 sec." },
        { name = "Lingering Barbs",
          text = "The torn Thorns leave 40% of their damage again over 6 sec." },
        { name = "Lunar Thorns",
          text = "Thorns torn from an enemy with your Moonfire deal 40% more." },
        { name = "Bursting Bramble",
          text = "Every 15th Thorn torn bursts: 30% of your spell power as Nature damage to every enemy within 10 " ..
              "yards." },
        { name = "Nature's Fury",
          text = "Each Thorn torn raises your Nature damage by 1% for 10 sec (10% at most)." },
      },
      builds = {
        { name = "The Thicket", mods = { "Into the Thicket", "Barbed Gale", "Lingering Barbs" },
          text = "Pull them in, tear twice, leave them bleeding." },
        { name = "The Moonbramble", mods = { "Swarming Thorns", "Raging Storm", "Lunar Thorns" },
          text = "The target bristles: one enemy, then the rest." },
        { name = "The Tempest", mods = { "Thorned Typhoon", "Cyclone of Thorns", "Bursting Bramble" },
          text = "Thorns from every side, flung through the pack." },
      },
    },
    { id = 70,
      name = "Rune of the Wildfire Trapper",
      role = "Melee DPS (Hunter, Survival)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_WildfireTrapper",
      keywords = "hunter survival melee raptor strike mongoose bite trap traps immolation explosive freezing frost " ..
          "snake black arrow explosive shot arcane shot wing clip serpent sting wildfire bomb bombs satchel fire",
      slots = { "Satchel", "Blast", "Chain" },
      builtFrom = "Your traps and Black Arrow",
      spentWith = "Raptor Strike",
      resource = "Wildfire Bombs, up to 4",
      core = "Laying a trap or firing Black Arrow loads Wildfire Bombs into your satchel (up to 4): a Fire trap " ..
          "(Immolation Trap, Explosive Trap) or Black Arrow loads 2, a Frost trap (Freezing Trap, Frost Trap) or " ..
          "Snake Trap 1, Explosive Shot 1. Raptor Strike and Mongoose Bite throw every loaded Bomb at their enemy: " ..
          "each bursts for 64% of your attack power as Fire damage. Every Bomb that bursts takes 1 sec off the " ..
          "cooldowns of your traps and Black Arrow.",
      loop = "Lay what is ready (Black Arrow, a Frost trap, Snake Trap); Raptor Strike throws the satchel every 6 sec.",
      mods = {
        { name = "Packed Powder",
          text = "A Fire trap or Black Arrow loads 3 Bombs (not 2)." },
        { name = "Black Powder",
          text = "Bombs deal 50% more to an enemy carrying your Black Arrow." },
        { name = "Serpent Powder",
          text = "Serpent Sting on an enemy without it loads a Bomb." },
        { name = "Clipped Fuse",
          text = "Wing Clip loads a Bomb (once every 12 sec)." },
        { name = "Primed Shells",
          text = "Arcane Shot loads a Bomb (once every 12 sec)." },
        { name = "Shrapnel Bomb",
          text = "Every enemy a Bomb strikes bleeds for 30% of its damage over 6 sec." },
        { name = "Heavy Charge",
          text = "Bombs deal 25% more to the enemy you throw them at." },
        { name = "Wide Blast",
          text = "Bombs also strike up to 4 other enemies within 8 yards for 20% of their damage." },
        { name = "Napalm",
          text = "A volley sets the ground ablaze where it bursts for 6 sec: 3.5% of your attack power as Fire " ..
              "damage each second to up to 5 enemies within 6 yards." },
        { name = "Serpent Bomb",
          text = "Bombs deal 15% more to an enemy carrying your Serpent Sting; a volley renews the sting on its " ..
              "enemy and lays it on up to 4 others within 8 yards." },
        { name = "Chain Reaction",
          text = "Every Bomb that bursts takes 2.5 sec off your traps and Black Arrow (not 1)." },
        { name = "Cluster Volley",
          text = "Each Bomb deals 20% more for every other Bomb in its volley." },
        { name = "Trapper's Ambush",
          text = "A trap of yours springing bursts a free Bomb at 50% on the enemy that sprang it (not Freezing " ..
              "Trap)." },
        { name = "Powder Keg",
          text = "A volley of 3 or more Bombs throws one more." },
        { name = "Last Rites",
          text = "Bombs deal 50% more to an enemy below 35% health." },
      },
      builds = {
        { name = "The Demolitionist", mods = { "Primed Shells", "Heavy Charge", "Cluster Volley" },
          text = "Shots and traps fill the satchel; big volleys, each Bomb heavier." },
        { name = "The Trapline", mods = { "Packed Powder", "Napalm", "Trapper's Ambush" },
          text = "Every trap a bomb of its own, the ground burning under the pack." },
        { name = "The Wildfire", mods = { "Primed Shells", "Wide Blast", "Chain Reaction" },
          text = "Bombs splash the pack and the traps never rest." },
      },
    },
    { id = 71,
      name = "Rune of the Fel Tempest",
      role = "Melee DPS (Demon Hunter, Havoc)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_FelTempest",
      keywords = "demon hunter havoc blade dance eye beam fel storm tempest tornado whirl immolation aura fel rush " ..
          "metamorphosis fel barrage chaos strike fire aoe pack",
      slots = { "Storm", "Fury", "Wake" },
      builtFrom = "Blade Dance and Eye Beam",
      spentWith = "The storms, on their own",
      resource = "Fel Storms, up to 3",
      core = "Blade Dance spins up a Fel Storm where you stand, for 6 sec. Eye Beam tears open a Greater Fel " ..
          "Storm at its target, for 12 sec: 50% stronger and wider. Up to 3 storms rage at a time (the oldest " ..
          "fades). A storm whirls to another enemy every second (one within 10 yards of it, the ones it has not " ..
          "struck first) and strikes every enemy within 5 yards of it (the Greater 7) for 13% of your attack " ..
          "power as Fire damage, 20% more for each different enemy it has struck (up to 5).",
      loop = "Havoc as ever; Blade Dance and Eye Beam on cooldown raise the storms, Chaos Strike between.",
      mods = {
        { name = "Hurricane",
          text = "Up to 5 storms at a time, and Blade Dance's last 10 sec." },
        { name = "Gaze of the Tempest",
          text = "Eye Beam's Greater Fel Storm lasts 20 sec." },
        { name = "Immolation Tempest",
          text = "Immolation Aura spins up a Fel Storm too." },
        { name = "Fel Rush Gale",
          text = "Fel Rush leaves a Fel Storm where it ends." },
        { name = "Barrage Storm",
          text = "Each pulse of Fel Barrage makes every storm strike at once." },
        { name = "Raging Winds",
          text = "Storms deal 30% more." },
        { name = "Wide Gale",
          text = "Storms strike every enemy within 8 yards of them (the Greater 10)." },
        { name = "Chaos Winds",
          text = "Chaos Strike on an enemy within 8 yards of a storm makes that storm strike at once and last 1 " ..
              "sec longer (twice its time at most)." },
        { name = "Searing Winds",
          text = "Every enemy a storm strikes burns for 40% of the strike over 6 sec." },
        { name = "Demon Winds",
          text = "Metamorphosis tears open a Greater Fel Storm, and storms whirl and strike twice a second while " ..
              "it lasts." },
        { name = "Fel Brand",
          text = "Enemies a storm strikes take 8% more damage from you for 3 sec." },
        { name = "Eye in the Storm",
          text = "Each storm that fades takes 6 sec off Eye Beam's cooldown." },
        { name = "Dancing Tempest",
          text = "Each strike of a storm takes 0.3 sec off Blade Dance's cooldown." },
        { name = "Fel Scar",
          text = "A storm that fades bursts: 3% of your attack power as Fire damage for each different enemy it " ..
              "struck (up to 5), to every enemy within 8 yards." },
        { name = "Gathering Storm",
          text = "A storm that has struck 5 different enemies deals 50% more." },
      },
      builds = {
        { name = "The Maelstrom", mods = { "Gaze of the Tempest", "Wide Gale", "Fel Scar" },
          text = "One long Greater storm and wide gales; every storm that dies scars the pack." },
        { name = "The Dancer", mods = { "Hurricane", "Raging Winds", "Dancing Tempest" },
          text = "Five storms, more dances: the pack in a whirl that never stops." },
        { name = "The Brand", mods = { "Gaze of the Tempest", "Chaos Winds", "Fel Brand" },
          text = "Chaos Strike drives the storm; everything it touches takes more." },
      },
    },
    { id = 72,
      name = "Rune of the Plaguefield",
      role = "Melee DPS (Death Knight)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_Plaguefield",
      keywords = "death knight blood unholy death and decay blood boil heart strike diseases frost fever blood " ..
          "plague pestilence death coil scourge strike horn of winter rot plaguefield eruption shadow aoe pack",
      slots = { "Ground", "Eruption", "Harvest" },
      builtFrom = "Death and Decay",
      spentWith = "Blood Boil and Heart Strike (erupt the Rot)",
      resource = "Rot on each enemy in the Plaguefield, 1-10 (ripe at 10)",
      core = "Death and Decay rots the ground under it into a Plaguefield for 30 sec (10 yards; your next Death " ..
          "and Decay moves it). Enemies in it catch your Frost Fever and Blood Plague and gather Rot (shown on " ..
          "them): a stack each second for each of your diseases on them, so 2 a second, up to 10. At 10 the Rot is " ..
          "ripe and stops growing. Each second the rot deals 0.9% of your attack power as Shadow damage for every " ..
          "stack. Blood Boil erupts the Rot of every enemy in the field, wherever you stand, and Heart Strike that " ..
          "of the enemies it strikes there: 5% of your attack power for every stack, 30% more if ripe, and the " ..
          "Rot starts over.",
      loop = "Death and Decay on the pack, then let the Rot ripen (5 sec: 10 stacks). Erupt it with Blood Boil " ..
          "(Heart Strike for one or two enemies), and let it ripen again. Erupting early wastes it; waiting past " ..
          "ripe wastes the growth.",
      mods = {
        { name = "Virulent Ground",
          text = "Rot gathers 3 a second instead of 2 on enemies carrying both of your diseases." },
        { name = "Desecration",
          text = "Enemies in the field take 8% more damage from you." },
        { name = "Festering Ground",
          text = "The rot deals 10% more for every 5 sec the field has stood (40% at most)." },
        { name = "Unending Decay",
          text = "Your Death and Decay's own damage lasts as long as the field (30 sec)." },
        { name = "Mass Grave",
          text = "The rot deals 8% more for each other enemy in the field (32% at most)." },
        { name = "Boiling Ground",
          text = "Eruptions deal 40% more." },
        { name = "Pestilent Eruption",
          text = "Pestilence erupts the field too, twice as hard." },
        { name = "Heartrot",
          text = "Heart Strike's eruption deals 60% more." },
        { name = "Seething Eruption",
          text = "Every enemy an eruption strikes seethes for 40% of it over 6 sec." },
        { name = "Bursting Rot",
          text = "An eruption also deals 1.5 sec of the rot at once to every enemy it strikes." },
        { name = "Death's Eruption",
          text = "Death Coil on an enemy in the field erupts the field at 16%, leaving the Rot." },
        { name = "Rotting Blades",
          text = "Heart Strike's eruption reaches every enemy in the field, 30% stronger." },
        { name = "Plague Reaper",
          text = "Scourge Strike on an enemy in the field erupts the Rot under it at 50%, leaving it." },
        { name = "Grave Hunger",
          text = "The rot deals 30% more to enemies below 35% health." },
        { name = "Horn of Rot",
          text = "Horn of Winter erupts the field." },
      },
      builds = {
        { name = "The Rotting Earth", mods = { "Virulent Ground", "Bursting Rot", "Horn of Rot" },
          text = "Three diseases' rot, every eruption a burst of it." },
        { name = "The Boiling Grave", mods = { "Mass Grave", "Boiling Ground", "Death's Eruption" },
          text = "The bigger the pack, the deeper the rot; Death Coil keeps it boiling." },
        { name = "The Heart of Rot", mods = { "Desecration", "Heartrot", "Plague Reaper" },
          text = "One enemy at a time: Heart Strike and Scourge Strike tear the rot up under it." },
      },
    },
}

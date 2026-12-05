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
      core = "Consecration becomes the Sanctified Paragon, an aura you switch on and off: cast Consecration to turn " ..
          "it on (paying its mana and cooldown), and again to turn it off for free. While on, it follows you and " ..
          "costs 1% of your base mana each second, ending if you run out. Every second it deals Holy damage to each " ..
          "enemy within 8 yards: one second of your Consecration's damage plus 15% of your power (your Holy spell " ..
          "power, or half your attack power if higher), 5% more for each other enemy in it (20% more with 4). In " ..
          "the aura, Judgment adds half a second of its damage, once every 6 sec; Crusader Strike doubles its next " ..
          "hit on that enemy; Holy Shock healing an ally also heals the most injured ally within 8 yards of them " ..
          "for 45% as much, once every 8 sec; Shield of Righteousness shields you for 9% of your maximum health for " ..
          "4 sec, once every 8 sec.",
      loop = "Turn the aura on with Consecration, then choose whether it damages, heals or shields your group.",
      mods = {
        {
          name = "Boundless Sanctity",
          text = "The aura reaches 12 yards instead of 8, and each other enemy in it adds 8% more damage instead of " ..
              "5%.",
        },
        {
          name = "Hallowed Footsteps",
          text = "The aura shrinks to 4 yards, but as you move you leave holy footprints, 4 yards around, that last " ..
              "2 sec and deal the aura's damage. An enemy is hit once a second, however many it stands in.",
        },
        {
          name = "Seat of the Paragon",
          text = "Standing still for 3 sec raises the aura's damage, healing and shields by 10% until you move.",
        },
        { name = "Consecrated Charge",
          text = "After you Charge, the aura reaches 4 yards farther for 4 sec and its next hit is 15% stronger. " ..
              "Once every 12 sec." },
        { name = "Sanctuary March",
          text = "Divine Shield while the aura is on makes its next 3 seconds cost no mana. Once every 60 sec." },
        {
          name = "Sanctified Condemnation",
          text = "Damage: each second the aura hits an enemy, that enemy takes 3% more damage from the aura, up to " ..
              "15% at 5 stacks. The stacks fade 2 sec after it leaves the aura.",
        },
        {
          name = "Merciful Ground",
          text = "Healing: the aura no longer deals damage. Every second it heals you and each injured party member " ..
              "in it for 60% of the damage it would deal one enemy, plus 9.6% of your spell power.",
        },
        {
          name = "Shelter of the Paragon",
          text = "Protection: the aura no longer deals damage. Every 5 sec it shields the most injured party member " ..
              "in it (you included) for 6 sec, absorbing three times the damage the aura would deal one enemy each " ..
              "second plus 48% of your spell power. One shield at a time.",
        },
        { name = "Radiant Judgment",
          text = "Damage: Judgment's extra hit in the aura is a whole second of the aura's damage instead of half. " ..
              "The aura keeps dealing damage." },
        { name = "Healing Light",
          text = "Healing: the aura no longer deals damage. Every second it heals you and each injured party member " ..
              "in it for 45% of the damage it would deal one enemy, plus 7.2% of your spell power. Your Flash Heal " ..
              "on the most injured of them heals them again for 90% of its amount, once every 8 sec." },
        {
          name = "Bastion of Faith",
          text = "The aura's damage, and Judgment's extra hit, cause 50% more threat. Needs Sanctified Condemnation " ..
              "or Radiant Judgment, which keep the aura dealing damage.",
        },
        {
          name = "Weight of the Unworthy",
          text = "An enemy the aura hits 3 seconds in a row moves 15% slower while it stays in the aura. Needs " ..
              "Sanctified Condemnation or Radiant Judgment, which keep the aura dealing damage.",
        },
        {
          name = "Measured Devotion",
          text = "The aura costs 0.75% of your base mana a second instead of 1%.",
        },
        { name = "Dawnward",
          text = "When Holy Shock's heal spreads to a second ally in the aura, that ally is also shielded for 20% " ..
              "of that second heal for 4 sec, once every 8 sec." },
        { name = "Paragon's Aegis",
          text = "Shield of Righteousness's shield in the aura absorbs 12% of your maximum health instead of 9%." },
      },
      builds = {
        {
          name = "The Living Sanctuary",
          mods = { "Boundless Sanctity", "Merciful Ground", "Measured Devotion" },
          text = "A 12-yard aura that heals your whole group every second, for less mana.",
        },
        {
          name = "The Immovable Paragon",
          mods = { "Seat of the Paragon", "Sanctified Condemnation", "Bastion of Faith" },
          text = "Stand still in the pack: the aura's damage keeps climbing and keeps every enemy's attention on " ..
              "you.",
        },
        {
          name = "The Hallowed March",
          mods = { "Hallowed Footsteps", "Sanctified Condemnation", "Weight of the Unworthy" },
          text = "Keep moving: a small aura and a trail of holy footprints that wear enemies down and slow them.",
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
      core = "Your Lightning Shield's orbs become charges: its own 3, plus up to 6 more you build (9 in all). With " ..
          "no Lightning Shield up, nothing charges. Lightning Bolt adds 1 charge, or 2 if it was cast instantly " ..
          "(for example with 5 stacks of Maelstrom Weapon). Chain Lightning adds 2 per cast. Earth Shock unleashes " ..
          "Fulmination: every charge above 3 strikes its target for 25% of your power (your Nature spell power or " ..
          "your attack power, whichever is higher) as Nature damage, and the whole strike is 8% stronger for each " ..
          "charge released (6 charges: 6 x 25% x 1.48 = 222% of your power). Your shield keeps its 3. Full Charge: " ..
          "at 9 charges your next Earth Shock costs no mana, and a Fulmination from a full shield deals 50% more. " ..
          "Lightning Bolt also arcs 20% of its damage to another enemy within 10 yards of its target.",
      loop = "Lightning Bolt and Chain Lightning charge your shield; Earth Shock releases every charge above 3.",
      mods = {
        { name = "Ball Lightning",
          text = "Lightning Bolt becomes Ball Lightning, a slow orb that zaps the nearest enemy within 8 yards " ..
              "every 0.5 sec for 10% of your power. On reaching its target it bursts for 38% of your power, half " ..
              "that to others within 8 yards. Adds 2 charges." },
        { name = "Overload",
          text = "Lightning Bolt has a 25% chance to strike its target again for half its damage and add 1 more " ..
              "charge." },
        { name = "Forked Conduit",
          text = "Lightning Bolt deals 20% more, and its arc hits 2 other enemies for 40% of its damage each " ..
              "instead of 1 for 20%." },
        { name = "Supercharge",
          text = "Chain Lightning adds 1 more charge for each enemy it hits, on top of its 2." },
        { name = "Maelstrom Conduit",
          text = "Lightning Bolt adds 2 charges instead of 1 (4 if cast instantly), plus 1 more for each Maelstrom " ..
              "Weapon stack it uses up." },
        { name = "Static Field",
          text = "While you hold 6 charges or more in combat, your shield zaps an enemy within 10 yards of you " ..
              "every 2 sec for 30% of your power. It uses up no charges." },
        { name = "Reflux",
          text = "Each charge you gain while your shield is already full strikes your target at once for 40% of " ..
              "your power instead of being lost." },
        { name = "Lightning Rod",
          text = "Earth Shock (or Storm Lance) marks its target with a Lightning Rod for 6 sec: your Lightning " ..
              "Bolts at it add 1 more charge (2 if cast instantly)." },
        { name = "Galvanize",
          text = "You deal 3% more Nature damage for each charge above 3 your shield holds (18% more at 9)." },
        { name = "Storm Battery",
          text = "While you are in combat, your shield gains a charge every 3 sec." },
        { name = "Storm Lance",
          text = "Earth Shock becomes Storm Lance, a 30-yard line of lightning. It strikes its target for 20% of " ..
              "your power plus 10% for each charge you hold, and up to 4 other enemies in the line for a quarter of " ..
              "that. It uses up no charges." },
        { name = "Chain Fulmination",
          text = "Fulmination deals 20% more, and arcs to 2 more enemies within 10 yards of its target for 30% of " ..
              "its damage each." },
        { name = "Aftershock",
          text = "Fulmination also burns its target for 40% of its damage again as Nature damage over 6 sec." },
        { name = "Overflow",
          text = "Your shield holds up to 12 charges instead of 9. Full Charge then needs 12, and its Fulmination " ..
              "deals 75% more instead of 50%." },
        { name = "Static Surge",
          text = "Releasing 5 or more charges with Fulmination makes your next Lightning Bolt instant, so it adds 2 " ..
              "charges." },
      },
      builds = {
        { name = "The Storm Caller", mods = { "Ball Lightning", "Static Field", "Storm Lance" },
          text = "Ball Lightning and a zapping shield hit everything near you, and Storm Lance strikes without " ..
              "spending charges." },
        { name = "The Battery", mods = { "Overload", "Galvanize", "Static Surge" },
          text = "Fill the shield fast with Overload, hit harder while it is full, and get an instant bolt after " ..
              "each big release." },
        { name = "The Stormblade", mods = { "Maelstrom Conduit", "Storm Battery", "Chain Fulmination" },
          text = "For melee shamans: Maelstrom Weapon and time in combat fill the shield, and Fulmination arcs to " ..
              "more enemies." },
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
      core = "Each attack you dodge or parry adds 27% of the blow to your Thunder; each attack you block adds 13%. " ..
          "Attacks from enemies other than your target add 40% as much. Thunder holds up to 20% of your maximum " ..
          "health (30% while you stand in your Thunderfield); its buff shows 1 stack per 1%. Stormstep: while you " ..
          "hold any Thunder, you dodge and parry your target's attacks 3% more often each. Revenge releases all " ..
          "your Thunder as Thunder Ward, a shield that absorbs three times that much damage for 10 sec (added to " ..
          "what is left of your last one), and a Thunder Strike on its target for 50% of your attack power plus 50% " ..
          "of the Thunder released, as Nature damage. Thunder Clap releases it the same way, its Thunder Strike " ..
          "hitting up to 5 enemies within 8 yards for 25% of your attack power plus 25% of the Thunder released, " ..
          "and lays a Thunderfield 8 yards around you for 16 sec.",
      loop = "Dodge, parry and block to charge Thunder; Revenge and Thunder Clap turn it into a shield and a " ..
          "strike.",
      mods = {
        { name = "Storm Reflexes",
          text = "Stormstep makes you dodge and parry your target's attacks 5% more often each instead of 3%." },
        { name = "Bulwark Thunder",
          text = "A blocked attack adds 22% of the blow to your Thunder instead of 13%." },
        { name = "Rolling Front",
          text = "Thunder Clap first adds 2% of your maximum health to your Thunder, then releases it." },
        { name = "Stormheart",
          text = "Each time an enemy's hit uses up one of your Lightning Shield orbs, you gain Thunder equal to 1% " ..
              "of your maximum health, once every 3 sec." },
        { name = "Consecrated Storm",
          text = "While you stand in your own Consecration, attacks you dodge, parry or block add 30% more Thunder." },
        { name = "Reverberating Impact",
          text = "Thunder Clap's Thunder Strike deals 50% of the Thunder released instead of 25%, and hits up to 8 " ..
              "enemies instead of 5." },
        { name = "Focused Peal",
          text = "Revenge's Thunder Ward is 15% larger." },
        { name = "Deafening Peal",
          text = "Enemies hit by a Thunder Strike attack 4% slower for 6 sec." },
        { name = "Flame Echo",
          text = "A Thunder Strike on an enemy with your Flame Shock also burns it for 40% of the strike's damage " ..
              "over 6 sec." },
        { name = "Frost Echo",
          text = "A Thunder Strike on an enemy with your Frost Fever also deals 25% of your attack power as Frost " ..
              "damage and slows its movement by 25% for 3 sec." },
        { name = "Commanding Thunder",
          text = "Revenge's Thunder Strike deals 10% more and causes twice the threat, and its target deals you 3% " ..
              "less damage for 6 sec." },
        { name = "Sheltering Reverberation",
          text = "Every Thunder Ward, from Revenge or Thunder Clap, absorbs 15% more." },
        { name = "Deafening Impact",
          text = "Enemies with your Thunder Clap's slow on them deal you 4% less physical damage." },
        { name = "Revenge of the Storm",
          text = "Revenge's Thunder Ward is 35% larger. Revenge also gives you 10 Rage, once every 8 sec." },
        { name = "Tidal Shield",
          text = "When your Earth Shield heals you, you gain Thunder equal to 8% of the heal, once every 6 sec." },
      },
      builds = {
        { name = "The Storm Wall", mods = { "Bulwark Thunder", "Reverberating Impact", "Sheltering Reverberation" },
          text = "Block to charge Thunder, then Thunder Clap for a bigger shield and a strike on up to 8 enemies." },
        { name = "The Hammer", mods = { "Storm Reflexes", "Focused Peal", "Commanding Thunder" },
          text = "Dodge and parry more often, then Revenge for a bigger shield and a strike that holds the boss on " ..
              "you." },
        { name = "The Deafening Front", mods = { "Rolling Front", "Deafening Peal", "Deafening Impact" },
          text = "Thunder Clap charges itself and leaves every enemy around you attacking slower and hitting you " ..
              "softer." },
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
      core = "Riptide places your Wellspring on its target for 20 sec. Another Riptide on that ally renews it; a " ..
          "Riptide on someone else moves it to them, with all it holds. The ally carrying it is its bearer. Every " ..
          "heal of yours on the bearer fills the Wellspring with 180% of that heal; it holds up to 900% of your " ..
          "spell power. The number on its icon shows how full it is, in percent. Chain Heal on the bearer heals " ..
          "them 20% more, keeps your Riptide on them, and releases the Wellspring: it heals the most injured ally " ..
          "within 12.5 yards of the bearer for up to 450% of your spell power, then the next most injured, up to 3 " ..
          "allies (with no one else near, the bearer). What is left stays in the Wellspring. A Riptide makes the " ..
          "next release within 8 sec 20% stronger. Out of combat the Wellspring empties.",
      loop = "Riptide the tank, heal the tank, then Chain Heal them to pour the Wellspring onto the group.",
      mods = {
        { name = "Flowing Waters",
          text = "In combat, every 6 sec the Wellspring heals the most injured ally within 8 yards of its bearer " ..
              "(not the bearer) for 60% of your spell power." },
        { name = "Lasting Spring",
          text = "The Wellspring holds 30% more: up to 1170% of your spell power." },
        { name = "Widening Waters",
          text = "The release reaches 18 yards instead of 12.5, and each ally it heals is also healed for 30% of " ..
              "your spell power over 6 sec." },
        { name = "Riptide Spring",
          text = "Healing Wave on the bearer also heals the most injured ally within 10 yards of them for 75% of " ..
              "your spell power, once every 8 sec." },
        { name = "Renewing Spring",
          text = "Your Renew's healing on the bearer fills the Wellspring three times as much (540% of each heal)." },
        { name = "Deep Current",
          text = "The release heals 40% more on an ally below half health and 10% more on anyone else." },
        { name = "Split Tributary",
          text = "The release heals 30% more in total, but no single ally gets more than half of it." },
        { name = "Concentrated Current",
          text = "The first ally the release reaches is healed 30% more." },
        { name = "Overflow",
          text = "When a heal would overfill the Wellspring, 70% of what does not fit heals the most injured ally " ..
              "within 12.5 yards of the bearer at once." },
        { name = "Guided Current",
          text = "Holy Shock healing the bearer makes the next release within 8 sec also heal one more ally, for " ..
              "25% of the release." },
        { name = "Tidal Shelter",
          text = "Each ally the release heals is also shielded for 25% of that heal for 4 sec." },
        { name = "Long Reach",
          text = "The release reaches 20 yards instead of 12.5 and heals 20% more." },
        { name = "Renewing Current",
          text = "Each ally the release heals is healed for 25% of that heal again over 4 sec." },
        { name = "Jade Current",
          text = "The first two Chain Heals you cast on your Soothing Mist target while channelling it go off at " ..
              "once without breaking the channel. Soothing Mist on the bearer fills the Wellspring like any heal." },
        { name = "Shielded Spring",
          text = "An ally the release heals who has your Power Word: Shield is also shielded for 30% of that heal " ..
              "for 4 sec." },
      },
      builds = {
        { name = "The Deep Well", mods = { "Lasting Spring", "Deep Current", "Tidal Shelter" },
          text = "A bigger Wellspring that heals allies in danger harder and shields everyone it reaches." },
        { name = "The Wide River", mods = { "Widening Waters", "Split Tributary", "Renewing Current" },
          text = "The release reaches farther, spreads over more allies and keeps healing them over time." },
        { name = "The Tidecaller", mods = { "Riptide Spring", "Overflow", "Long Reach" },
          text = "Healing Wave and an overfilled Wellspring heal extra allies, and the release reaches 20 yards." },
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
      core = "While you channel Soothing Mist on an ally, every heal of yours on that ally spills over: a Wandering " ..
          "Mist heals your most injured other ally within 20 yards of them for 180% of that heal. That counts each " ..
          "second of Soothing Mist's own healing, and Vivify, Enveloping Mist or any other heal you cast on them. " ..
          "Vivify and Enveloping Mist cast on your Soothing Mist target go off at once, without breaking the " ..
          "channel. A Wandering Mist that lands on an ally with your Renew heals 15% more.",
      loop = "Channel Soothing Mist on whoever needs it most and weave heals into it; the mist finds the next ally.",
      mods = {
        { name = "Flowing Currents",
          text = "Wandering Mist reaches 30 yards instead of 20, and each one also heals the next most injured ally " ..
              "for 20% of its healing." },
        { name = "Drifting Mist",
          text = "Each Wandering Mist heals the 2 most injured allies instead of 1, for 60% as much each (108% of " ..
              "your heal)." },
        { name = "Gathering Mists",
          text = "Wandering Mist heals allies below half health for 60% more." },
        { name = "Renewing Mist",
          text = "A Wandering Mist on an ally with your Renew makes that Renew last 2 sec longer (up to 6 sec more " ..
              "per Renew), once every 3 sec." },
        { name = "Tidal Mist",
          text = "A Wandering Mist on an ally with your Riptide also heals the most injured ally within 8 yards of " ..
              "them for 150% of it, once every 6 sec." },
        { name = "Comforting Veil",
          text = "Enveloping Mist cast on your Soothing Mist target also wraps the most injured ally within 20 " ..
              "yards of them in a Lesser Enveloping Mist that heals 90% as much over 6 sec. One at a time." },
        { name = "Vivacious Flow",
          text = "Vivify cast on your Soothing Mist target while you channel heals 15% more." },
        { name = "Peaceful Focus",
          text = "Soothing Mist heals 60% more on an ally who has your Enveloping Mist." },
        { name = "Holy Thread",
          text = "Holy Shock on your Soothing Mist target goes off at once without breaking the channel, and its " ..
              "Wandering Mist heals twice as much." },
        { name = "Chain of Jade",
          text = "Chain Heal on your Soothing Mist target goes off at once without breaking the channel, once every " ..
              "8 sec." },
        { name = "Lingering Mist",
          text = "Each Wandering Mist also heals its ally for 15% of it again over 4 sec." },
        { name = "Rolling Mist",
          text = "Starting Soothing Mist on a new ally within 1 sec of ending it on the last one leaves that last " ..
              "ally 4 more seconds of healing at three times Soothing Mist's rate, once every 12 sec." },
        { name = "Jade Shelter",
          text = "Every Wandering Mist also shields its ally for 15% of its healing for 4 sec." },
        { name = "Renewing Breath",
          text = "A Wandering Mist on an ally with your Renew heals 60% more instead of 15%." },
        { name = "Earthen Cocoon",
          text = "A Wandering Mist on an ally below half health also shields them for 60% of its healing for 4 sec." },
      },
      builds = {
        { name = "The Mistwalker", mods = { "Flowing Currents", "Vivacious Flow", "Rolling Mist" },
          text = "Your mist reaches farther and jumps to extra allies, and switching targets leaves healing behind." },
        { name = "The Jade Wall", mods = { "Gathering Mists", "Peaceful Focus", "Jade Shelter" },
          text = "Pour extra healing into allies in danger and shield everyone the mist touches." },
        { name = "The Gentle Rain", mods = { "Drifting Mist", "Comforting Veil", "Lingering Mist" },
          text = "Each mist heals two allies, and lesser Enveloping Mists and healing over time spread across the " ..
              "group." },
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
      core = "Beacon of Light becomes Dawn Vow: instant, free, usable between your other abilities, on a 6 sec " ..
          "cooldown. It vows yourself or an ally within 40 yards (with no vowed ally, you count as vowed). " ..
          "Judgment, Crusader Strike or Holy Shock on an enemy marks it with Dawn Mark for 10 sec. Each of them " ..
          "(Holy Shock's heal too) also sends a Dawn Echo from your vowed ally, at most once every 3 sec. The echo " ..
          "heals the most injured ally within 10 yards of your vowed ally for 420% of your power, and strikes your " ..
          "marked enemy, if it is within 20 yards of them, for 15% of your power as Holy damage. Your power is the " ..
          "higher of your Holy spell power and half your attack power. The Doctrine you pick changes this heal and " ..
          "strike.",
      loop = "Vow your tank, then Judgment, Crusader Strike or Holy Shock: each echo heals near them and strikes " ..
          "your mark.",
      mods = {
        { name = "Mercy",
          text = "The echo heals for 465% of your power instead of 420%. Its strike stays at 15%." },
        { name = "Retribution",
          text = "The echo strikes your marked enemy for 100% of your power instead of 15%, and heals for 315% " ..
              "instead of 420%." },
        { name = "Communion",
          text = "Echoes take turns: one heals for 465% of your power and strikes for 15%, the next heals for 270% " ..
              "and strikes for 100%." },
        { name = "Earthen Oath",
          text = "While your Earth Shield is on your vowed ally, each echo also shields them for 75% of your power " ..
              "for 4 sec. The heal stays at 420%." },
        { name = "Crusader's Flame",
          text = "The echo strikes your marked enemy for 80% of your power and heals for 315%. If your Flame Shock " ..
              "is on that enemy, it also deals 50% of your power as Fire damage." },
        { name = "Dawnwave",
          text = "The echo runs in a line from your vowed ally to your marked enemy, healing up to 3 allies and " ..
              "striking up to 3 enemies along it for 70% each. A lone marked enemy takes the full strike." },
        { name = "Sunburst",
          text = "Each echo also heals up to 2 more allies near your vow for 25% of its heal each." },
        { name = "Sacred Ground",
          text = "Each echo leaves holy ground 4 yards around your vowed ally for 4 sec. Every second it heals the " ..
              "most injured ally standing in it for 30% of your power." },
        { name = "Dawnfire",
          text = "The echo's strike deals 50% more as an extra Dawnfire hit, and the most injured ally near your " ..
              "vow is healed for what that extra hit dealt." },
        { name = "Chain of Grace",
          text = "Chain Heal on your vowed ally makes your next echo within 6 sec heal one more ally for 40% of its " ..
              "heal." },
        { name = "Steadfast",
          text = "Holy Shock leaves an afterimage on your vowed ally for 6 sec: the next echo after it goes off a " ..
              "second time at 30% strength." },
        { name = "Passing the Torch",
          text = "Moving your Dawn Vow to a different ally heals them for 90% of your power." },
        { name = "Shared Pilgrimage",
          text = "Once you or your vowed ally have moved 8 yards since the last echo, the next echo heals one more " ..
              "ally for 40% of its heal (the most injured again if no one else is hurt)." },
        { name = "Renewed Oath",
          text = "Every echo while your Renew is on your vowed ally makes that Renew last 2 sec longer (up to 6 sec " ..
              "more per Renew)." },
        { name = "Searing Vow",
          text = "Lava Lash on your marked enemy also sends an echo (still at most once every 3 sec)." },
      },
      builds = {
        { name = "The Merciful", mods = { "Mercy", "Sunburst", "Steadfast" },
          text = "Healing first: every echo heals more and reaches extra allies beside your vow." },
        { name = "The Crusader", mods = { "Retribution", "Dawnwave", "Shared Pilgrimage" },
          text = "Damage first: echoes strike hard and run a line of light from your vow to your mark." },
        { name = "The Pilgrim", mods = { "Communion", "Sacred Ground", "Passing the Torch" },
          text = "Echoes alternate a big heal and a big strike, leave healing ground, and moving your vow heals." },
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
      core = "Mind Flay calls a Hollow Echo, a shadow of yourself, for 10 sec (up to 3 at once; a fourth replaces " ..
          "the oldest). It follows you and channels its own Mind Flay on your target (else the enemy it was called " ..
          "for, else the nearest within 40 yards). Each second it deals 45% of one second of your Mind Flay, plus " ..
          "5% more for each of your damage over time effects on that enemy (up to 5). Mind Blast turns every echo " ..
          "on Mind Blast's target: each fires a barrage of 3 shadow bolts, 0.4 sec apart, each 60% of one second of " ..
          "your Mind Flay. A barrage that ends on an enemy with your Shadow Word: Pain leaves a shadowy patch there " ..
          "for 4 sec, dealing 18% of your spell power each second to up to 5 enemies in it. The first bolt of each " ..
          "barrage also strikes another enemy with your Corruption within 8 yards for half.",
      loop = "Mind Flay to call your echoes, then Mind Blast to turn their barrages on your target.",
      mods = {
        { name = "Following Shadows",
          text = "Your echoes keep following you, and their Mind Flay deals 15% more damage." },
        { name = "Haunted Ground",
          text = "Your echoes stay where they were called instead of following you, reach enemies up to 50 yards " ..
              "away instead of 40, and their Mind Flay deals 20% more damage." },
        { name = "Possession",
          text = "Each echo stays on the enemy it was called for and follows it while it lives, and their Mind Flay " ..
              "deals 20% more damage." },
        { name = "Plague Sermon",
          text = "Barrage bolts deal 20% more damage to an enemy with your Corruption." },
        { name = "Moonlit Congregation",
          text = "An echo's Mind Flay on an enemy with your Moonfire also deals 10% of your spell power as Arcane " ..
              "damage, once every 2 sec for each echo." },
        { name = "Unison",
          text = "Your echoes fire their barrages together instead of one after another, and each bolt deals 20% " ..
              "more: 72% of one second of your Mind Flay." },
        { name = "Dissonance",
          text = "Mind Blast sends each echo's barrage at a different enemy with your Shadow Word: Pain, your " ..
              "target first. Echoes left over fire at your target." },
        { name = "Accusation",
          text = "Instead of bolts, each echo screams in a line toward Mind Blast's target, hitting up to 5 enemies " ..
              "along it for 90% of one second of your Mind Flay each." },
        { name = "Devouring Command",
          text = "Shadow Bolt turns your oldest echo on its target with a Shadow hit of 30% of your spell power, " ..
              "once every 8 sec. It fires no barrage." },
        { name = "Frostbound Sermon",
          text = "A Frostbolt on an echo's enemy makes that echo's next barrage hit one other enemy within 8 yards " ..
              "with each bolt, for half damage." },
        { name = "Last Word",
          text = "As a Hollow Echo's 10 sec run out, it strikes its enemy for 3 seconds of its own Mind Flay at " ..
              "once." },
        { name = "Procession",
          text = "Mind Blast moves your echoes beside their barrage's target, and the first bolt of each barrage " ..
              "deals 30% more damage." },
        { name = "Silent Witness",
          text = "While you are moving, your echoes' Mind Flay deals 25% more damage." },
        { name = "Feeding the Void",
          text = "While you channel Drain Soul on an echo's enemy, that echo's Mind Flay deals 20% more damage." },
        { name = "Renewed Witness",
          text = "A barrage that finishes while your Renew is on you heals you for 90% of your spell power, once " ..
              "every 8 sec." },
      },
      builds = {
        { name = "The Choir", mods = { "Following Shadows", "Unison", "Procession" },
          text = "Echoes stay at your side, fire together, then gather beside the target for a stronger first bolt." },
        { name = "The Plague of Whispers", mods = { "Possession", "Dissonance", "Silent Witness" },
          text = "Echoes stick to their own enemies and spread their barrages over everything with your Shadow " ..
              "Word: Pain." },
        { name = "The Last Rites", mods = { "Haunted Ground", "Accusation", "Last Word" },
          text = "Echoes hold their ground, scream through lines of enemies, and strike once more as they fade." },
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
      core = "Fireball embeds a Sunshard in its target for 10 sec. Up to 5 enemies can carry one; a sixth replaces " ..
          "the oldest, and a Sunshard is lost if its enemy dies. Frostbolt on an enemy with a Sunshard fractures " ..
          "it: 90% of your spell power as Frostfire damage to that enemy and 55% to up to 4 other enemies within 8 " ..
          "yards, and the enemy's core breaks (Broken Core, 8 sec). Your next Fireball on a Broken Core collapses " ..
          "it: 60% of your spell power as Frostfire damage to that enemy and up to 4 others within 6 yards, and " ..
          "every enemy it hits gets a new Sunshard. Ice Lance on a Broken Core deals 35% of your spell power as " ..
          "Frost damage, once per core. A fracture on an enemy with your Flame Shock makes it last 2 sec longer (up " ..
          "to 6 sec more per Flame Shock).",
      loop = "Fireball to shard, Frostbolt to fracture, then Fireball on the Broken Core to collapse it and shard " ..
          "them all.",
      mods = {
        { name = "Twin Suns",
          text = "A fracture embeds a Sunshard in every enemy it splashes that has neither a Sunshard nor a Broken " ..
              "Core. With no other enemy within 8 yards, it deals 25% more to its target." },
        { name = "Orbiting Sun",
          text = "2 sec after a fracture, its shard swings back and strikes the same enemy for 35% of the " ..
              "fracture's damage." },
        { name = "Solar Anchor",
          text = "A Sunshard stays where its enemy stood for its 10 sec, even if that enemy dies, and Frostbolt on " ..
              "any enemy within 6 yards of it fractures it. Fractures deal 30% more to their target." },
        { name = "Lunar Shard",
          text = "A fracture on an enemy with your Moonfire also deals 45% of your spell power as Arcane damage to " ..
              "it and to every enemy the fracture splashes." },
        { name = "Storm Shard",
          text = "Chain Lightning embeds a Sunshard in every enemy it hits. Fracturing those Sunshards also deals " ..
              "65% of your spell power as Nature damage to their enemy." },
        { name = "Splinterstorm",
          text = "A fracture also bursts in a cone up to 12 yards away from you, hitting up to 4 other enemies for " ..
              "60% of the fracture's damage. With no other enemy within 8 yards, the target takes 25% more." },
        { name = "Solar Lance",
          text = "A fracture also pierces up to 3 enemies behind its target, within 15 yards, for 110% of the " ..
              "fracture's damage. With no other enemy within 8 yards, the target takes 25% more." },
        { name = "Scalding Ground",
          text = "A fracture leaves scalding ground 6 yards around it for 4 sec, dealing 11% of your spell power as " ..
              "Frostfire damage each second to up to 5 enemies in it." },
        { name = "Frozen Flash",
          text = "Ice Lance also fractures a Sunshard, once every 6 sec." },
        { name = "Flame Burst",
          text = "Fractures deal 25% more to an enemy with your Flame Shock, and such a fracture spreads your Flame " ..
              "Shock to every enemy it splashes, once every 6 sec." },
        { name = "Implosion",
          text = "The collapse deals 50% more damage." },
        { name = "Chain Reaction",
          text = "The collapse also fractures one other Sunshard within 8 yards at half damage. With none near, it " ..
              "strikes its own target for half a fracture (45% of your spell power)." },
        { name = "Second Sunrise",
          text = "1 sec after the collapse, it strikes again for 60% of its damage on every enemy it hit." },
        { name = "Shattering Lance",
          text = "Ice Lance on a Broken Core deals 70% of your spell power instead of 35%, to it and up to 2 other " ..
              "enemies within 6 yards, and your next Fireball within 6 sec casts 20% faster." },
        { name = "Frostfire Collapse",
          text = "Frostfire Bolt does both jobs, 15% stronger: it fractures a Sunshard, collapses a Broken Core, or " ..
              "embeds a Sunshard in an enemy with neither." },
      },
      builds = {
        { name = "The Twin Suns", mods = { "Twin Suns", "Scalding Ground", "Chain Reaction" },
          text = "Fractures spread new Sunshards and burn the ground, and each collapse sets off another shard." },
        { name = "The Lance", mods = { "Orbiting Sun", "Solar Lance", "Implosion" },
          text = "Focus one enemy: fractures hit it twice and pierce those behind it, and the collapse hits 50% " ..
              "harder." },
        { name = "The Frostfire Mage", mods = { "Solar Anchor", "Splinterstorm", "Second Sunrise" },
          text = "Fractures burst in a cone through the pack, and every collapse strikes twice." },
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
      core = "Eviscerate calls a phantom assassin behind its target. 0.6 sec after Eviscerate it strikes that enemy " ..
          "for 290% of Eviscerate's damage and sweeps up to 2 other enemies within 8 yards of it for 30% of its " ..
          "strike. It cannot land critical hits and does not trigger your other effects, poisons included. More " ..
          "combo points mean a bigger Eviscerate, so a bigger phantom. Each phantom strike makes your Energy " ..
          "regenerate 100% faster for 8 sec, and your next Sinister Strike within 6 sec costs 10 less Energy. " ..
          "Backstab marks its target for 6 sec: the phantom uses up the mark to deal 25% more. On an enemy with " ..
          "your Shadow Word: Pain, the phantom also leaves Phantom Wound: 20% of its damage over 6 sec.",
      loop = "Build combo points, then Eviscerate: your blow first, the phantom's a moment later.",
      mods = {
        { name = "Executioner",
          text = "The phantom deals 30% more damage: 377% of Eviscerate's damage." },
        { name = "Thousand Cuts",
          text = "The phantom strikes 3 times, 0.2 sec apart, for 334% of Eviscerate's damage in all. Each cut " ..
              "sweeps nearby enemies too." },
        { name = "Shadow Cleave",
          text = "The phantom's sweep hits up to 3 other enemies for 40% of its strike (116% of Eviscerate's damage " ..
              "each) instead of 2 for 30%." },
        { name = "Frost Phantom",
          text = "The phantom's strike on an enemy with your Frost Fever also deals 20% of your attack power as " ..
              "Frost damage." },
        { name = "Flame Phantom",
          text = "The phantom's strike on an enemy with your Flame Shock also deals 20% of your spell power as Fire " ..
              "damage." },
        { name = "Fatal Opening",
          text = "The phantom strikes 0.1 sec after Eviscerate instead of 0.6, and your next Sinister Strike, " ..
              "Backstab, Hemorrhage or Ghostly Strike within 6 sec costs 10 less Energy." },
        { name = "Perfect Ambush",
          text = "The phantom waits 2 sec instead of 0.6, then strikes 30% harder: 377% of Eviscerate's damage." },
        { name = "Open Wound",
          text = "Instead of striking, the phantom opens a bleed: 348% of Eviscerate's damage over 4 sec, on its " ..
              "sweep targets too. A new bleed refreshes the old one rather than stacking." },
        { name = "Marked Execution",
          text = "The phantom's strike on an enemy with your Hunter's Mark also hits one other enemy within 8 yards " ..
              "for half its damage." },
        { name = "Corrupted Blade",
          text = "The phantom's strike on an enemy with your Corruption also deals 25% of its damage as Shadow " ..
              "damage over 6 sec." },
        { name = "Death Follows",
          text = "If its target dies before the phantom strikes, it strikes the nearest enemy within 10 yards " ..
              "instead." },
        { name = "Vanishing Act",
          text = "Each phantom strike gives you 30% more movement speed for 3 sec." },
        { name = "Marked for Murder",
          text = "Backstab's mark makes the phantom deal 40% more damage instead of 25%." },
        { name = "Restoring Phantom",
          text = "A phantom strike while your Renew is on you heals you for 90% of your spell power, once every 10 " ..
              "sec." },
        { name = "Bleeding Follow-Through",
          text = "The phantom's strike on an enemy with your Rend makes your next Sinister Strike within 6 sec deal " ..
              "20% more damage." },
      },
      builds = {
        { name = "The Headsman", mods = { "Executioner", "Perfect Ambush", "Marked for Murder" },
          text = "One enemy: Backstab to mark it, then a slower, much bigger phantom strike." },
        { name = "The Shadow Dance", mods = { "Shadow Cleave", "Fatal Opening", "Death Follows" },
          text = "The phantom strikes at once, sweeps 3 enemies, and moves on if its target dies." },
        { name = "The Bleeding Edge", mods = { "Thousand Cuts", "Open Wound", "Vanishing Act" },
          text = "The phantom leaves a big bleed on every enemy it reaches, and you run faster after each strike." },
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
      core = "Kill Command, besides its normal effect on your pet, unleashes a Spectral Beast, a ghostly copy of " ..
          "your pet, on your pet's enemy (else your target) for 10 sec. Multi-Shot sends a Spectral Beast at each " ..
          "enemy it hits, also for 10 sec. Each beast bites its prey every 1.5 sec for 11% of your ranged attack " ..
          "power and tears up to 2 other enemies within 5 yards of it for 90% as much. Up to 8 hunt at once; a new " ..
          "one sends the oldest away. When its prey dies, a beast hunts on: your target, else the nearest enemy. " ..
          "Beasts need a living pet. During Bestial Wrath, Kill Command's cooldown drops to 5 sec, and a beast that " ..
          "hunts for 4 sec joins every second. A beast's bite deals 15% more to an enemy with your Hunter's Mark. " ..
          "Arcane Shot on a beast's prey makes the next bite on it within 6 sec deal 20% more.",
      loop = "Multi-Shot and Kill Command whenever they are ready; Bestial Wrath to unleash the whole pack.",
      mods = {
        { name = "Alpha Predator",
          text = "Spectral Beasts bite and tear 25% harder." },
        { name = "Pack Ravager",
          text = "A beast's tear reaches up to 3 other enemies instead of 2, for 80% of its bite instead of 90%." },
        { name = "Ghostfang",
          text = "Each bite and tear also makes its enemy bleed for 10% of it every second for 4 sec. A new bleed " ..
              "refreshes the old one rather than stacking." },
        { name = "Marked Alpha",
          text = "A beast's bite deals 50% more to an enemy with your Hunter's Mark instead of 15%." },
        { name = "Frostfang",
          text = "Each bite on an enemy with your Frost Fever also deals 2.5% of your ranged attack power as Frost " ..
              "damage." },
        { name = "Fixed Prey",
          text = "Spectral Beasts bite the first enemy they were sent at 20% harder (they still hunt on when it " ..
              "dies)." },
        { name = "Long Hunt",
          text = "Spectral Beasts hunt for 14 sec instead of 10, and Bestial Wrath's beasts for 6 sec instead of 4." },
        { name = "Scattering Volley",
          text = "Multi-Shot hits up to 4 enemies, sending a beast at each." },
        { name = "Arcane Hunt",
          text = "Arcane Shot's stronger next bite deals 80% more instead of 20%." },
        { name = "Storm Hunt",
          text = "Lightning Bolt sends all your beasts to its target, and the next beast bite within 6 sec adds 20% " ..
              "of your spell power as Nature damage. Once every 6 sec." },
        { name = "Final Pounce",
          text = "As a Spectral Beast's time runs out, it pounces for 150% of a bite, tearing nearby enemies too." },
        { name = "Frenzied Farewell",
          text = "As a Spectral Beast's time runs out, it bites 4 times in a quick flurry, each 40% of a bite and " ..
              "each tearing too." },
        { name = "Parting Howl",
          text = "As a Spectral Beast's time runs out, Multi-Shot's cooldown drops by 1 sec." },
        { name = "Marked Finale",
          text = "As a Spectral Beast's time runs out, it pounces on the enemy with your Hunter's Mark for 45% of " ..
              "your ranged attack power, and up to 2 enemies within 5 yards of it for half that." },
        { name = "Healing Companion",
          text = "As a Spectral Beast's time runs out with your Mend Pet on your pet, it heals your pet for 15% of " ..
              "its maximum health and bites its prey for 40% of your ranged attack power, tearing too." },
      },
      builds = {
        { name = "The Alpha", mods = { "Alpha Predator", "Fixed Prey", "Final Pounce" },
          text = "Harder bites on the first enemy, and a big pounce as each beast fades." },
        { name = "The Pack", mods = { "Pack Ravager", "Scattering Volley", "Frenzied Farewell" },
          text = "Multi-Shot sends more beasts, whose tears and final flurries hit every enemy nearby." },
        { name = "The Huntmaster", mods = { "Ghostfang", "Long Hunt", "Parting Howl" },
          text = "Beasts hunt longer and make enemies bleed, and each fading beast speeds up Multi-Shot." },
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
      core = "Each Arcane Blast that hits gives you 1 Arcane Insight, a buff that stacks up to 4 and lasts 15 sec " ..
          "(each new stack renews it). With 3 or more, your next Arcane Missiles spends all of it: it costs no " ..
          "mana, and 2 Insight missiles fly with the channel for each Insight spent, each dealing 75% of an Arcane " ..
          "Missile's damage. The channel's own missiles count as Insight missiles too. If the channel is " ..
          "interrupted, the missiles not yet fired are lost. When this empowered Arcane Missiles finishes, your " ..
          "next Arcane Blast within 6 sec is instant. Arcane Explosion that hits 3 or more enemies gives 1 Insight " ..
          "(once a cast). A Lightning Bolt hit gives 1 Insight, once every 8 sec. Arcane Barrage spends up to 2 " ..
          "Insight: it deals 15% more for each, and hits one other enemy within 8 yards for 30% of its damage for " ..
          "each.",
      loop = "Arcane Blast until you have 3 Insight, then Arcane Missiles, then the instant Arcane Blast it gives.",
      mods = {
        { name = "Accelerated Thought",
          text = "Every third Arcane Blast that hits gives 2 Insight instead of 1." },
        { name = "Expanding Intellect",
          text = "A critical Arcane Blast gives 2 extra Insight. An Arcane Explosion that gives Insight and crits " ..
              "gives 1 extra." },
        { name = "Patient Calculation",
          text = "Insight stacks up to 6 instead of 4. The volley still caps at 8 missiles, but spending 5 or 6 " ..
              "makes each deal 30% more for each Insight above 4 (60% more at 6)." },
        { name = "Storm Conduit",
          text = "A Lightning Bolt hit on an enemy your Arcane Blast hit in the last 15 sec makes the Insight " ..
              "missiles of your next empowered Arcane Missiles within 8 sec deal 50% more." },
        { name = "Starfall Equation",
          text = "A Starfire hit gives 2 Insight and makes your next Arcane Blast within 6 sec deal 50% more. Once " ..
              "every 6 sec." },
        { name = "Focused Intention",
          text = "Insight missiles deal 25% more damage to their target." },
        { name = "Fractured Thought",
          text = "Each Insight missile also hits up to 2 other enemies within 8 yards of its target for 35% of its " ..
              "damage. With no other enemy that close, it deals 25% more instead." },
        { name = "Lingering Equation",
          text = "Insight missiles leave Arcane Echo on their target: 40% of their damage again over 6 sec. A new " ..
              "Echo adds to what is left of the last." },
        { name = "Missile Shards",
          text = "A Frostbolt hit gives 1 Insight (once every 8 sec) and readies your next empowered Arcane " ..
              "Missiles within 15 sec: it fires 4 extra Insight missiles, and its first one also hits 2 other " ..
              "enemies within 8 yards for half." },
        { name = "Arcane Charge",
          text = "Finishing an empowered Arcane Missiles charges you for 6 sec: your next Arcane Blast also deals " ..
              "60% of your Arcane spell power, or your next Arcane Explosion also deals 30% of it to up to 5 " ..
              "enemies within 8 yards." },
        { name = "Unbound Mind",
          text = "An empowered Arcane Missiles does not channel: you fire only its Insight missiles, one every 0.3 " ..
              "sec, 10% stronger, and you are free to move and cast." },
        { name = "Mental Reserves",
          text = "Finishing an empowered Arcane Missiles restores 3% of your maximum mana, and your Arcane Blasts " ..
              "deal 30% more for 6 sec." },
        { name = "Overclocked Intellect",
          text = "All the Insight missiles fly as the channel starts, 0.15 sec apart, and deal 20% more. " ..
              "Interrupting the channel no longer loses them." },
        { name = "Kindled Thought",
          text = "A Fire Blast hit within 6 sec of finishing an empowered Arcane Missiles fires 4 Insight missiles " ..
              "at its target (once for each empowered channel)." },
        { name = "Shocking Clarity",
          text = "Finishing an empowered Arcane Missiles while your Lightning Shield is up strikes its target for " ..
              "20% of your Nature spell power as Nature damage for each Insight spent." },
      },
      builds = {
        { name = "The Focus", mods = { "Accelerated Thought", "Focused Intention", "Unbound Mind" },
          text = "Build Insight faster, hit harder with each missile, and fire the volley without channeling." },
        { name = "The Storm", mods = { "Expanding Intellect", "Fractured Thought", "Mental Reserves" },
          text = "Crits build Insight, missiles splash onto nearby enemies, and each volley restores mana." },
        { name = "The Patient", mods = { "Patient Calculation", "Lingering Equation", "Overclocked Intellect" },
          text = "Bank up to 6 Insight, then fire every missile at once and let them echo." },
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
      core = "A Pyroblast that hits leaves a Phoenix Ember on its target for 8 sec. Only one Ember exists at a " ..
          "time: a new Pyroblast hit moves it. Fire Blast on the Ember's target uses it up and calls a phoenix: it " ..
          "appears high behind you and dives onto that enemy at 20 yards a second. On the way it burns up to 4 " ..
          "enemies it flies over for 25% of that Pyroblast's damage each. It strikes its target for 50%, and up to " ..
          "4 other enemies within 8 yards of the target for 40%. Every enemy that strike hits catches Phoenix Burn: " ..
          "30% of your Fire spell power over 6 sec. Your Pyroblast deals 15% more to an enemy with your Phoenix " ..
          "Burn. If the phoenix flies over your Flame Shock target, it erupts for 20% of your Fire spell power on " ..
          "up to 3 enemies within 6 yards (once per phoenix). \"Alone\" below means no other enemy within 8 yards " ..
          "of the phoenix's target.",
      loop = "Pyroblast an enemy, then Fire Blast it to send the phoenix; Pyroblast hits harder on burning enemies.",
      mods = {
        { name = "Sun Talon",
          text = "The phoenix's strike on its target deals 35% more: about 68% of the Pyroblast's damage instead of " ..
              "50%." },
        { name = "Broadwing",
          text = "The phoenix's path is 6 yards wide instead of 3. Enemies it flies over take 35% of the " ..
              "Pyroblast's damage instead of 25%, and enemies near its target 50% instead of 40%." },
        { name = "Ashen Flock",
          text = "Three smaller phoenixes dive instead of one, each dealing 40% of the usual damage (120% in all). " ..
              "Each one that ends its flight makes your next Pyroblast cast 5% faster, up to 15%, for 6 sec." },
        { name = "Flamekeeper",
          text = "If the Ember's target has your Flame Shock, the phoenix strikes it for 35% more." },
        { name = "Lava Flock",
          text = "A Lava Burst hit on the Ember's target adds one more, smaller phoenix to the next dive, dealing " ..
              "60% of the usual damage (once for each Ember)." },
        { name = "Homeward Flame",
          text = "The phoenix flies twice as fast, 40 yards a second. When its flight ends, your Fire Blast's " ..
              "cooldown is 2 sec shorter." },
        { name = "Death Spiral",
          text = "After its strike, the phoenix circles its target for 2 sec, then strikes it again for 35% of the " ..
              "Pyroblast's damage." },
        { name = "Wild Flight",
          text = "After its strike, the phoenix swoops through up to 2 other enemies within 10 yards of its target, " ..
              "striking each for 40% of the Pyroblast's damage. Alone, its strike deals 30% more." },
        { name = "Blazing Path",
          text = "The first time each phoenix flies through your Flamestrike, it deals 40% of your Fire spell power " ..
              "to up to 4 enemies in it. Alone, its strike deals 25% more." },
        { name = "Hot Pursuit",
          text = "A Scorch hit on the Ember's target makes every hit of your next phoenix deal 30% more (lasts 8 " ..
              "sec)." },
        { name = "Scorched Earth",
          text = "The phoenix leaves a trail of fire that lasts 4 sec: each second, up to 5 enemies on it burn for " ..
              "12% of the Pyroblast's damage. Standing on several patches still burns once." },
        { name = "Clinging Embers",
          text = "Every enemy the phoenix hits also burns for 40% of that hit over 6 sec. A new burn adds to what " ..
              "is left of the last." },
        { name = "Rebirth",
          text = "When the phoenix's flight ends, it bursts for 30% of the Pyroblast's damage on up to 5 enemies " ..
              "within 6 yards of it. Ashen Flock's three phoenixes burst only once." },
        { name = "Wildfire Return",
          text = "When the phoenix's flight ends, your Flame Shock on its target spreads to up to 4 enemies within " ..
              "8 yards. Its hits on enemies near its target deal 30% more to those with your Flame Shock. Alone, " ..
              "its strike on a Flame Shocked target deals 35% more." },
        { name = "Phoenix Nest",
          text = "When the phoenix's flight ends, it leaves a nest of fire for 6 sec: each second, up to 5 enemies " ..
              "within 6 yards of it take 6% of the Pyroblast's damage." },
      },
      builds = {
        { name = "The Sun", mods = { "Sun Talon", "Homeward Flame", "Scorched Earth" },
          text = "One fast, hard-hitting phoenix that leaves a trail of fire behind it." },
        { name = "The Pyre", mods = { "Broadwing", "Death Spiral", "Clinging Embers" },
          text = "A wide phoenix that strikes its target twice and leaves everything it hits burning." },
        { name = "The Flock", mods = { "Ashen Flock", "Wild Flight", "Rebirth" },
          text = "Three phoenixes that swoop through nearby enemies and burst where they land." },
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
      core = "Arcane Barrage that hits also sets an Arcane Orb loose, at most once every 12 sec. As it is set loose " ..
          "it strikes the Barrage's target for one bolt; a bolt is 20% of that Barrage's damage. The Orb flies " ..
          "toward that target at 20 yards a second until it reaches an enemy, then drifts on at 1.5 yards a second. " ..
          "For 6 sec it fires a bolt every second at its target if that enemy is within 10 yards of the Orb, else " ..
          "at the nearest enemy that close. Each bolt bursts as it hits: up to 4 other enemies within 6 yards of " ..
          "the enemy hit take 60% of the bolt. A new Orb replaces the last. Your Arcane Blast on the Orb's target " ..
          "makes its next bolt deal 35% more. Arcane Explosion cast within 8 yards of the Orb also hits up to 5 " ..
          "enemies within 8 yards of it for a bolt each, once every 4 sec.",
      loop = "Arcane Barrage to loose the Orb, then Arcane Blast its target while the bolts burst through the pack.",
      mods = {
        { name = "Wandering Star",
          text = "Each enemy the Orb flies through takes 2 bolts' damage (40% of the Barrage's damage), once per " ..
              "enemy, up to 5 enemies." },
        { name = "Event Horizon",
          text = "The Orb flies to its target's spot and stays there. Its bolts deal 20% more to enemies within 5 " ..
              "yards of it." },
        { name = "Satellite",
          text = "The Orb circles you for 8 sec instead of 6, and fires its bolts from you at enemies up to 40 " ..
              "yards away instead of 10." },
        { name = "Orbital Lightning",
          text = "A Lightning Bolt hit on the Orb's target calls down 3 bolts' worth of Nature damage on it, " ..
              "bursting like a bolt. Once every 4 sec." },
        { name = "Starward Satellite",
          text = "The Orb's bolts deal 30% more to your Moonfire target, and their bursts spread that Moonfire to " ..
              "the enemies they hit." },
        { name = "Astral Focus",
          text = "The Orb's hits deal 20% more to its target." },
        { name = "Constellation",
          text = "Each bolt also strikes up to 2 other enemies within the Orb's reach for 50% of its damage. With " ..
              "no other enemy in reach, it strikes its target again for 35%." },
        { name = "Prismatic Lance",
          text = "Each bolt becomes a lance that also pierces up to 3 enemies up to 10 yards behind its target for " ..
              "80% of its damage. With no other enemy within 8 yards of its target, it deals 15% more." },
        { name = "Arcane Resonance",
          text = "While the Orb is out, each of your Arcane Missiles that hits its target makes the Orb fire an " ..
              "extra bolt at it (up to 5 for each channel)." },
        { name = "Distant Spark",
          text = "A Fire Blast hit on the Orb's target makes the Orb flare: 2 bolts' worth of damage to every enemy " ..
              "within 8 yards of the Orb. Once every 8 sec." },
        { name = "Supernova",
          text = "When the Orb's time ends, it explodes for 4.5 bolts (90% of the Barrage's damage) on up to 5 " ..
              "enemies within 8 yards." },
        { name = "Dying Light",
          text = "When the Orb's time ends, it fires 3 last bolts at your current target (else its own), each worth " ..
              "1.3 bolts (26% of the Barrage's damage) and bursting like any bolt." },
        { name = "Astral Remnant",
          text = "When the Orb's time ends, it leaves a field for 6 sec: each second, up to 5 enemies within 6 " ..
              "yards of it take 80% of a bolt." },
        { name = "Unstable Orb",
          text = "Each Arcane Blast hit on the Orb's target, and each Arcane Explosion within 8 yards of it (once " ..
              "every 2 sec), gives it a charge, up to 5. When its time ends, it bursts for 1.5 bolts per charge on " ..
              "up to 5 enemies within 8 yards." },
        { name = "Binary Star",
          text = "When the Orb's time ends, it shrinks and lasts 4 sec longer, firing 4 more bolts, one a second, " ..
              "at 85% strength. They burst too." },
      },
      builds = {
        { name = "The Comet", mods = { "Wandering Star", "Astral Focus", "Supernova" },
          text = "An Orb that tears through the pack, hits its target harder, and ends in a big explosion." },
        { name = "The Star", mods = { "Event Horizon", "Constellation", "Dying Light" },
          text = "An Orb that parks on its target, hits two more enemies with every bolt, and fires a last volley." },
        { name = "The Moon", mods = { "Satellite", "Prismatic Lance", "Astral Remnant" },
          text = "An Orb that circles you, lances lines of enemies up to 40 yards away, and leaves a damaging " ..
              "field." },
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
      core = "Prayer of Mending no longer bounces. Instead it places a Guiding Star on its target for 12 sec. The " ..
          "star heals its bearer as it arrives and then every 2 sec, each time for 135% of a Prayer of Mending heal " ..
          "(a \"star heal\"). Each star heal on the same bearer heals 10% more than the last, up to 30% more; a new " ..
          "star on that same ally keeps this growth. Only Greater Heal moves the star: Greater Heal on anyone else " ..
          "in your party or raid (yourself included) sends it to them, at most once every 3 sec. The move starts " ..
          "the growth over and shields the new bearer for 75% of a star heal for 6 sec. The star only heals a " ..
          "bearer within 40 yards of you. Star heals on your Renew target heal 15% more. When the star arrives on " ..
          "your Earth Shield target, it also heals one injured ally within 10 yards of them for 75% of a star heal.",
      loop = "Prayer of Mending on the tank and let the star grow; Greater Heal someone else only to move it.",
      mods = {
        { name = "Steady Light",
          text = "Star heals heal 30% more." },
        { name = "Shared Light",
          text = "Each star heal also heals the most injured other ally within 10 yards of the bearer for 50% of " ..
              "it." },
        { name = "Sheltering Light",
          text = "Once the star's growth is at its maximum, each star heal also shields the bearer for 50% of that " ..
              "heal for 6 sec." },
        { name = "Earthen Star",
          text = "Each star heal on your Earth Shield target also heals one injured ally within 10 yards of them " ..
              "for 62.5% of a star heal (before growth). No Earth Shield charge is used." },
        { name = "Moonlit Star",
          text = "Star heals on your Rejuvenation target heal 35% more, and each makes that Rejuvenation last 1 sec " ..
              "longer, up to 4 sec more for each cast." },
        { name = "Rising Star",
          text = "The star's growth goes up to 60% instead of 30% (six heals in a row)." },
        { name = "Quickened Light",
          text = "Flash Heal on the star's bearer makes the star heal them at once, without delaying its next " ..
              "regular heal. Once every 4 sec." },
        { name = "Seeking Light",
          text = "Every third star heal also heals the most injured ally within 15 yards of the bearer for the same " ..
              "amount. If the bearer dies, the star moves to that ally instead of fading." },
        { name = "Chain Guidance",
          text = "Chain Heal cast on the star's bearer also heals each ally it jumps to for 75% of a star heal." },
        { name = "Holy Passage",
          text = "Holy Shock on the star's bearer makes the star heal them at once for 90% of a star heal." },
        { name = "Final Benediction",
          text = "When the star's 12 sec run out, it heals its bearer at once for 2.5 star heals, at their grown " ..
              "size." },
        { name = "Afterglow",
          text = "When the star's 12 sec run out, it leaves Afterglow on its bearer: 3.25 star heals, at their " ..
              "grown size, spread over 8 sec." },
        { name = "Parting Grace",
          text = "When the star's 12 sec run out, it shields its bearer for 2.5 star heals, at their grown size, " ..
              "for 6 sec, and they move 30% faster for 3 sec." },
        { name = "Tidal Farewell",
          text = "When the star's 12 sec run out, it heals its bearer for 2.5 star heals, at their grown size, and " ..
              "refreshes your Riptide on them to its full time (or places it, if you know Riptide)." },
        { name = "Renewed Farewell",
          text = "When the star's 12 sec run out, it heals its bearer for 2.5 star heals, at their grown size, and " ..
              "refreshes your Renew on them to its full time (or places it, if you know Renew)." },
      },
      builds = {
        { name = "The Beacon", mods = { "Steady Light", "Rising Star", "Final Benediction" },
          text = "Keep one ally under a star that grows twice as far and ends with a big heal." },
        { name = "The Guardian", mods = { "Shared Light", "Chain Guidance", "Afterglow" },
          text = "The tank's star heals spill onto the group and end with a heal over time." },
        { name = "The Seeker", mods = { "Sheltering Light", "Seeking Light", "Parting Grace" },
          text = "A grown star shields the tank, every third heal finds the most hurt ally, and the end shields and " ..
              "speeds the bearer." },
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
      core = "Each Starfire that hits calls a lunar owl. 1 sec later it dives on the same enemy for 75% of that " ..
          "Starfire's damage, strikes up to 2 other enemies within 6 yards for 30% of that, and marks its target " ..
          "with Moonlit Prey for 8 sec. Up to 3 owls can wait to dive at once; one whose target dies fades. Your " ..
          "Wrath on an enemy with Moonlit Prey calls the owl back through it: this return strike deals 30% of your " ..
          "Nature spell power and uses up the Prey. An owl diving on your Moonfire target makes that Moonfire last " ..
          "2 sec longer, up to 6 sec more for each cast. Owls dive 20% harder on your Hunter's Mark target, and " ..
          "there the return strike also hits one other enemy within 8 yards for half.",
      loop = "Starfire to send owls diving; Wrath the enemies they mark to call them back.",
      mods = {
        { name = "Moonpiercer",
          text = "Owls deal 20% more to the enemy they dive on: 90% of the Starfire's damage. Their hits on nearby " ..
              "enemies are unchanged." },
        { name = "Silver Wings",
          text = "Each dive strikes up to 4 other enemies within 6 yards for 35% of its damage, instead of 2 for " ..
              "30%." },
        { name = "Lunar Flock",
          text = "Each owl strikes 3 times, 1 sec apart, for 40% of its damage each (120% in all). Every strike " ..
              "hits nearby enemies; only the first lays Moonlit Prey. The last makes your next Starfire within 5 " ..
              "sec cost 20% less mana." },
        { name = "Sentinel of the Hunt",
          text = "With your Hunter's Mark on an enemy, Starfire calls a Sentinel instead of an owl: it strikes your " ..
              "marked target at once, after 3 sec and after 6 sec, each for 45% of an owl's damage, following the " ..
              "mark. While it hunts, Starfire calls owls as usual." },
        { name = "Frostfeather",
          text = "Half of each dive is Frost damage, and 1 sec later the owl strikes again for 20% of the dive as " ..
              "Frost. A Frostbolt hit on an enemy an owl is about to dive on bursts for 25% of your Frost spell " ..
              "power on it and up to 2 others within 6 yards (once per owl)." },
        { name = "Swift Judgment",
          text = "Owls dive 0.1 sec after Starfire instead of 1 sec. Each owl makes your next Starfire within 5 sec " ..
              "cast 10% faster." },
        { name = "Patient Vigil",
          text = "Owls wait 3 sec instead of 1, then dive for 20% more damage." },
        { name = "Lunar Guidance",
          text = "Owls dive 15% harder on your Moonfire target and make that Moonfire last 4 sec longer instead of " ..
              "2, up to 8 sec more for each cast." },
        { name = "Command the Hunt",
          text = "Your Arcane Shot or Aimed Shot on your Hunter's Mark target, while an owl is waiting to dive or a " ..
              "Sentinel is hunting, makes it strike that target for 25% of your Arcane spell power. Once every 6 " ..
              "sec." },
        { name = "Sun and Moon",
          text = "The return strike also deals 15% of your Nature spell power to up to 4 other enemies within 6 " ..
              "yards." },
        { name = "Lunar Wound",
          text = "Each owl strike wounds its target for 60% of that strike again over 6 sec. A new wound adds to " ..
              "what is left of the last." },
        { name = "Guiding Wings",
          text = "Every third owl makes your next Starfire within 5 sec instant, and you move 20% faster for 5 sec." },
        { name = "Twilight Hunt",
          text = "Your Wrath on Moonlit Prey also calls an owl that dives for 65% of that Wrath's damage, and the " ..
              "return strike makes your next Wrath on that enemy within 5 sec deal 25% more." },
        { name = "Hunter's Pursuit",
          text = "An owl or Sentinel striking your Hunter's Mark target leaves Exposed Prey on it for 6 sec (once " ..
              "every 4 sec): your next Starfire on it deals 25% more, or your next Arcane Shot, Aimed Shot or " ..
              "Steady Shot on it deals an extra 50% of your Arcane spell power." },
        { name = "Elune's Chosen",
          text = "Every second owl dives twice: a second full dive 0.5 sec after the first." },
      },
      builds = {
        { name = "The Hunter", mods = { "Moonpiercer", "Swift Judgment", "Lunar Wound" },
          text = "Owls that dive almost at once, hit their target harder, and leave a wound." },
        { name = "The Flock", mods = { "Silver Wings", "Patient Vigil", "Guiding Wings" },
          text = "Owls that wait, then hit whole packs, while your Starfire turns instant on the move." },
        { name = "The Watcher", mods = { "Lunar Flock", "Sun and Moon", "Twilight Hunt" },
          text = "Owls that strike three times, and Wrath that calls more owls and hits harder." },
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
      core = "Wrath leaves Sunlight on its target for 18 sec. Your Starfire on an enemy with Sunlight turns it into " ..
          "a collision: 100% of your Arcane spell power to that enemy and 90% of that to up to 4 other enemies " ..
          "within 8 yards. It then leaves Moonlight on the target for 18 sec. Your Wrath on an enemy with Moonlight " ..
          "flares: 40% of your Nature spell power to it and 75% of that to up to 4 other enemies within 8 yards, " ..
          "then leaves fresh Sunlight, so the cycle starts again. Up to 5 enemies can carry your Sunlight or " ..
          "Moonlight at once (the oldest loses it). A collision on your Moonfire target also hits the nearest other " ..
          "enemy within 8 yards for 40% of it. Each flare on your Insect Swarm target makes it last 2 sec longer, " ..
          "up to 6 sec more for each cast. Lightning Bolt on an enemy with Moonlight also flares, for 75% of a " ..
          "normal flare, but leaves no Sunlight; once every 6 sec per enemy.",
      loop = "Wrath, then Starfire, then Wrath on the same enemy; that last Wrath starts the cycle again.",
      mods = {
        { name = "Perfect Alignment",
          text = "The collision deals 40% more: 140% of your Arcane spell power." },
        { name = "Converging Skies",
          text = "The collision's and the flare's hits on nearby enemies deal 30% more and reach 12 yards instead " ..
              "of 8." },
        { name = "Astral Rupture",
          text = "Instead of hitting at once, the collision ruptures each enemy it strikes for 150% of that hit " ..
              "over 6 sec. A new rupture adds to what is left of the last. A flare on a ruptured enemy deals the " ..
              "rupture's next second of damage at once." },
        { name = "Flame Eclipse",
          text = "A collision on your Flame Shock target also deals 45% of your Fire spell power as Fire damage to " ..
              "every enemy the collision strikes." },
        { name = "Lunar Aftershock",
          text = "2 sec after a collision, an aftershock hits up to 5 enemies within 8 yards of its target for 30% " ..
              "of the collision's damage." },
        { name = "Long Twilight",
          text = "Sunlight and Moonlight last 22 sec instead of 18. Each full second Sunlight was on an enemy adds " ..
              "5% to the collision on it, up to 25%." },
        { name = "Crossed Horizons",
          text = "The collision leaves Moonlight for 6 sec on the nearby enemies it hits that carry no mark. Your " ..
              "flare's hit on a nearby enemy with Moonlight deals 80% more and uses up that Moonlight." },
        { name = "Steady Orbit",
          text = "Each flare makes your next Wrath or Starfire within 5 sec cast 40% faster." },
        { name = "Tidal Flare",
          text = "Lightning Bolt's flare deals 100% of a normal flare instead of 75%, and leaves Sunlight." },
        { name = "Twin Moons",
          text = "A collision on your Moonfire target spreads that Moonfire, with the time it has left, to every " ..
              "nearby enemy the collision hits that does not have it." },
        { name = "Solar Return",
          text = "The flare deals 80% more: 72% of your Nature spell power." },
        { name = "Lunar Dominance",
          text = "Each flare makes your next Starfire within 5 sec cast 50% faster and cost 20% less mana." },
        { name = "Eventide",
          text = "Each flare leaves a field for 4 sec: each second, up to 5 enemies within 6 yards of it take 12% " ..
              "of your Arcane spell power. Up to 4 fields can be out at once." },
        { name = "Insect Renewal",
          text = "Flares on your Insect Swarm target deal 40% more and spread that Insect Swarm, with the time it " ..
              "has left, to up to 4 enemies within 8 yards that lack it." },
        { name = "Total Eclipse",
          text = "Every third flare also sets off a collision on its target (nearby hits included), without using " ..
              "up or leaving Sunlight or Moonlight." },
      },
      builds = {
        { name = "The Eclipse", mods = { "Perfect Alignment", "Long Twilight", "Solar Return" },
          text = "Slower cycles that make each collision and flare hit much harder." },
        { name = "The Constellation", mods = { "Converging Skies", "Crossed Horizons", "Lunar Dominance" },
          text = "Spread Moonlight across the pack so your flares hit every marked enemy harder." },
        { name = "The Wanderer", mods = { "Astral Rupture", "Steady Orbit", "Eventide" },
          text = "Collisions that burn over time, faster casts, and fields of damage where you flare." },
        { name = "The Swarm", mods = { "Astral Rupture", "Twin Moons", "Insect Renewal" },
          text = "Collisions that burn over time while Moonfire and Insect Swarm spread through the pack." },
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
      core = "Barkskin cast in Bear Form also raises Ursoc's Guard for 16 sec: a shield that absorbs damage worth " ..
          "48% of your maximum health. That Barkskin comes back 30 sec sooner, and each main-hand swing in Bear " ..
          "Form (Maul included) brings it back 3 sec sooner. Your first Swipe during the guard adds 9% of your " ..
          "maximum health to it. Maul during the guard releases the impact, once per guard: up to 3 enemies in a " ..
          "10-yard cone in front of you take 75% of your attack power plus all the damage the guard has absorbed so " ..
          "far (that part at most 40% of your maximum health). The guard stays up afterwards until it is used up or " ..
          "runs out; leaving Bear Form ends it. Mangle marks its target for 6 sec: it deals you 5% less damage, and " ..
          "an impact that hits it also deals 20% of your attack power, with extra threat, to up to 4 enemies within " ..
          "8 yards of it. Earth Shock during the guard makes your next impact deal 15% more, half as Nature damage.",
      loop = "Barkskin in Bear Form, Mangle and Swipe while the guard soaks, then Maul for the impact.",
      mods = {
        { name = "Crushing Champion",
          text = "The impact deals 30% more damage." },
        { name = "Packbreaker",
          text = "The impact hits up to 6 enemies instead of 3." },
        { name = "Unbroken Champion",
          text = "Maul no longer releases the impact. It comes on its own when the guard is used up or runs out, " ..
              "deals 25% more, and counts everything the guard absorbed." },
        { name = "Stoneguard",
          text = "If your Earth Shield heals you during the guard, the impact deals 20% more. No extra Earth Shield " ..
              "charge is used." },
        { name = "Thunderbear",
          text = "Thunder Clap during the guard makes the impact also deal 20% of your attack power as Nature " ..
              "damage to each enemy it hits." },
        { name = "Rolling Guard",
          text = "Swipe adds its 9% of your maximum health to the guard up to 3 times per guard instead of once." },
        { name = "Earthen Hide",
          text = "The guard absorbs 20% more when raised: 57.6% of your maximum health." },
        { name = "Ursoc's Challenge",
          text = "An enemy with Mangle's mark deals you 11% less damage instead of 5%." },
        { name = "Rending Maul",
          text = "The impact makes each enemy it hits that has your Mangle bleed for 30% of the impact's damage " ..
              "over 6 sec." },
        { name = "Earthshock Roar",
          text = "Earth Shock during the guard adds 12% of your maximum health to it, once per guard." },
        { name = "Defiant Roar",
          text = "The impact causes 50% more threat." },
        { name = "Restoring Force",
          text = "The impact heals you for 30% of the damage the impact deals, up to 9% of your maximum health." },
        { name = "Bear's Momentum",
          text = "After the impact, your next Maul within 6 sec deals 20% more damage." },
        { name = "Lifebloom Hide",
          text = "An impact while your Regrowth is on you heals you for 180% of your Nature spell power, up to 18% " ..
              "of your maximum health." },
        { name = "Shielding Roots",
          text = "Barkskin in Bear Form while your Rejuvenation is on you also shields you for 18% of your maximum " ..
              "health for 4 sec." },
      },
      builds = {
        { name = "The Bulwark", mods = { "Packbreaker", "Earthen Hide", "Defiant Roar" },
          text = "Hold a whole pack: a bigger guard, and an impact that hits 6 enemies and grabs their attention." },
        { name = "The Breaker", mods = { "Crushing Champion", "Rolling Guard", "Bear's Momentum" },
          text = "Grow the guard with every Swipe, then hit hard with the impact and the Maul after it." },
        { name = "The Stoneheart", mods = { "Unbroken Champion", "Ursoc's Challenge", "Restoring Force" },
          text = "Let the guard break on its own for a bigger impact, take less damage, and heal from it." },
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
      core = "While this rune is bound, Sinister Strike becomes Sabre Slash (same damage and combo point), Arcane " ..
          "Shot becomes Pistol Shot and Rapid Fire becomes Broadside; you get each only if you know the ability it " ..
          "replaces. Every third Sabre Slash that hits readies Opening Shot for 8 sec (you can hold only one). " ..
          "Pistol Shot needs Opening Shot: 10 Energy, 6 sec cooldown, an enemy within 20 yards, 110% of your attack " ..
          "power as Physical damage and 1 combo point. After a Pistol Shot, your next Sabre Slash within 6 sec " ..
          "deals 15% more and also hits one other enemy within 5 yards for 40% of its damage. Eviscerate while " ..
          "Opening Shot is ready makes your next Pistol Shot deal 10% more per combo point spent (up to 50%). A " ..
          "Fire Blast hit makes your next Pistol Shot within 8 sec explode for 20% of your attack power plus 20% of " ..
          "your Fire spell power on up to 3 enemies within 8 yards of its target. Broadside is a finishing move (35 " ..
          "Energy, 12 sec cooldown): three blasts, each dealing 45% of your attack power plus 7% per combo point as " ..
          "Fire damage to its target and up to 7 other enemies within 8 yards.",
      loop = "Sabre Slash until Opening Shot is ready, Eviscerate, then Pistol Shot; Broadside spends points on " ..
          "packs.",
      mods = {
        { name = "Heavy Caliber",
          text = "Pistol Shot deals 40% more damage." },
        { name = "Gunslinger",
          text = "Pistol Shot fires twice, 0.25 sec apart, each for 65% of its damage; it still grants only 1 combo " ..
              "point." },
        { name = "Scattershot",
          text = "Pistol Shot spreads in a cone: up to 3 other enemies in front of you, as far as 10 yards past its " ..
              "target, take half its damage." },
        { name = "Flame Pistol",
          text = "Fire Blast's powder explosion deals 35% more and hits up to 5 enemies instead of 3." },
        { name = "Storm Pistol",
          text = "Pistol Shot while your Lightning Shield is up also deals 25% of your Nature spell power as Nature " ..
              "damage to its target." },
        { name = "Powder and Steel",
          text = "The Sabre Slash after a Pistol Shot deals 30% more instead of 15%." },
        { name = "Between the Eyes",
          text = "Eviscerate while Opening Shot is ready makes your next Pistol Shot deal 15% more per combo point " ..
              "instead of 10% (up to 75%)." },
        { name = "Loaded Powder",
          text = "A Fire Blast hit loads 2 powder explosions instead of 1, and they wait 16 sec instead of 8: each " ..
              "of your next 2 Pistol Shots explodes." },
        { name = "Marked Shot",
          text = "Pistol Shot on your Hunter's Mark target makes your next Sabre Slash within 6 sec deal 25% more " ..
              "damage." },
        { name = "Frozen Powder",
          text = "Pistol Shot on an enemy with your Frost Fever bursts for 20% of your attack power as Frost damage " ..
              "on up to 3 enemies within 6 yards of it. Once every 8 sec." },
        { name = "Quick Draw",
          text = "Every second Sabre Slash that hits readies Opening Shot, instead of every third." },
        { name = "Cut and Run",
          text = "Pistol Shot makes you move 25% faster for 4 sec." },
        { name = "Efficient Duelist",
          text = "Pistol Shot gives back its 10 Energy, once every 6 sec." },
        { name = "Healing Powder",
          text = "Pistol Shot while your Renew is on you heals you for 90% of your Holy spell power. Once every 10 " ..
              "sec." },
        { name = "Arcane Powder",
          text = "Pistol Shot makes your next Pistol Shot within 12 sec deal 25% more damage." },
      },
      builds = {
        { name = "The Gunslinger", mods = { "Gunslinger", "Powder and Steel", "Quick Draw" },
          text = "Ready Pistol Shot every other Sabre Slash, fire it twice, and follow with a stronger slash." },
        { name = "The Executioner", mods = { "Heavy Caliber", "Between the Eyes", "Efficient Duelist" },
          text = "Eviscerate to load one huge Pistol Shot, and get its Energy back." },
        { name = "The Scatterer", mods = { "Scattershot", "Loaded Powder", "Cut and Run" },
          text = "Pistol Shots that spray the pack and explode after a Fire Blast, then speed you away." },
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
      core = "Stormbringer: each of your melee swings that hits (Windfury's included) has a 20% chance to finish " ..
          "Stormstrike's cooldown and make your next Stormstrike within 10 sec cost no mana. Molten Charge: " ..
          "Stormstrike makes your next Lava Lash within 8 sec deal 40% more. Each time your Flame Shock deals its " ..
          "damage over time, it has a 25% chance to finish Lava Lash's cooldown (at most once every 1.5 sec). " ..
          "Eruption: Lava Lash on an enemy you hit with Stormstrike in the last 8 sec deals 55% of your attack " ..
          "power as Nature damage to up to 10 enemies within 8 yards of it. Discharge: while your Lightning Shield " ..
          "is up, your melee abilities also strike their target with it, once a second: its usual damage plus a " ..
          "third of your Nature spell power plus 10% of your attack power. The shield keeps its charges.",
      loop = "Stormstrike, then Lava Lash the same enemy; your swings and Flame Shock keep resetting both.",
      mods = {
        { name = "Thunderbomb",
          text = "Stormstrike becomes Thunderbomb: you throw a bomb at an enemy up to 20 yards away that bursts 1 " ..
              "sec later for 65% of your weapon damage as Nature damage to up to 10 enemies within 8 yards. Each " ..
              "enemy hit counts as hit by Stormstrike, and Stormbringer resets it." },
        { name = "Static Strikes",
          text = "Stormstrike uses up to 3 of your Lightning Shield charges, never the last one, each striking its " ..
              "target with a discharge." },
        { name = "Eye of the Tempest",
          text = "Stormstrike deals 100% more damage when no other enemy is within 8 yards of its target." },
        { name = "Echoing Strike",
          text = "Stormstrike strikes its target twice more, 1 sec apart, each for 40% of its damage as Nature " ..
              "damage." },
        { name = "Overcharge",
          text = "Stormbringer's chance is 45% instead of 20%." },
        { name = "Magma Breaker",
          text = "Lava Lash becomes Magma Breaker: 35% of your weapon damage as Fire damage to up to 8 enemies in a " ..
              "10-yard cone in front of you, and your Flame Shock on any of them spreads to all of them." },
        { name = "Molten Spread",
          text = "Lava Lash spreads your Flame Shock from its target to up to 4 enemies within 8 yards that lack " ..
              "it." },
        { name = "White-Hot",
          text = "Lava Lash burns its target for 40% of your attack power as Fire damage over 6 sec, and each other " ..
              "enemy its Eruption hits for a quarter of that. A new burn adds to what is left of the last." },
        { name = "Hot Hand",
          text = "Flame Shock finishes Lava Lash's cooldown 60% of the time instead of 25%, and a Lava Lash reset " ..
              "this way deals 60% more." },
        { name = "Cinder Echo",
          text = "Lava Lash deals your last Stormstrike's damage again as Fire damage to its target, and 40% of " ..
              "that to each other enemy its Eruption hits." },
        { name = "Stormfront",
          text = "Stormstrike and Lava Lash raise a storm around you for 16 sec: every 2 sec it deals 8% of your " ..
              "attack power as Nature damage to up to 5 enemies within 8 yards." },
        { name = "Tempo",
          text = "Each time you follow Stormstrike with Lava Lash, or Lava Lash with Stormstrike, you gain a stack " ..
              "of Tempo for 10 sec: 4% more damage each, up to 5 stacks." },
        { name = "Ride the Lightning",
          text = "Each time Stormbringer or Flame Shock resets Stormstrike or Lava Lash, your melee attack speed " ..
              "rises by 40% for 6 sec." },
        { name = "Maelstrom",
          text = "Each time Stormbringer or Flame Shock resets Stormstrike or Lava Lash, you gain 3 stacks of " ..
              "Maelstrom Weapon." },
        { name = "Violent Grounding",
          text = "Each discharge also strikes up to 3 other enemies within 8 yards of its target for half its " ..
              "damage." },
      },
      builds = {
        { name = "The Bombardier", mods = { "Thunderbomb", "Magma Breaker", "Stormfront" },
          text = "Throw bombs and sweep cones of fire across the pack under a constant storm." },
        { name = "The Duelist", mods = { "Eye of the Tempest", "Cinder Echo", "Tempo" },
          text = "Double-damage Stormstrikes on a lone enemy, echoed by Lava Lash, with stacking damage." },
        { name = "The Maelstrom", mods = { "Overcharge", "Hot Hand", "Maelstrom" },
          text = "Reset Stormstrike and Lava Lash as often as possible and turn each reset into Maelstrom Weapon." },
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
      core = "Fire Blast works in Cat Form, at its own mana cost and cooldown. Cast on an enemy bleeding from your " ..
          "own Rake, Rip or Blazing Bleed, it ignites Cinder Wound: 70% of your attack power plus 100% of your " ..
          "spell power as Fire damage over 6 sec, dealt every 2 sec. The bleed stays. A new Cinder Wound keeps what " ..
          "the old one had left, up to twice a fresh one. Shred on an enemy with your Cinder Wound adds 10% of your " ..
          "attack power as Fire damage, once every 3 sec for each enemy. Ferocious Bite on it makes the wound last " ..
          "1 sec longer for each combo point (up to 5 sec more for each wound). Fire Blast on an enemy with both " ..
          "your Flame Shock and your Cinder Wound copies what is left of the wound to one more enemy within 8 yards " ..
          "that has none, once every 8 sec. Flame Shock (usable in Cat Form) readies your next Claw or Swipe within " ..
          "10 sec. Claw becomes Blazing Strike: its hit lands again on a second enemy within 5 yards, and both take " ..
          "Blazing Bleed, 60% of your attack power over 6 sec. Swipe becomes Fiery Explosion: 55% of your attack " ..
          "power as Fire damage to up to 8 enemies within 8 yards, each left with a fresh Cinder Wound.",
      loop = "Rake or Rip, Fire Blast to ignite Cinder Wound, Shred and Bite to feed it; Flame Shock, then Claw or " ..
          "Swipe.",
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
          text = "Blazing Strike hits up to 2 other enemies within 5 yards for half its damage, instead of one for " ..
              "its full damage. With no other enemy that close, its target takes 25% more." },
        { name = "Living Flame",
          text = "Cinder Wound deals 15% more damage." },
        { name = "Flame Shock Claws",
          text = "Blazing Strike on your Flame Shock target deals 25% more, as extra Fire damage." },
        { name = "Frozen Embers",
          text = "Fire Blast on your Frost Fever target also deals 20% of your attack power as Frost damage, once " ..
              "every 6 sec." },
        { name = "Ember Rush",
          text = "Fire Blast makes you move 20% faster for 4 sec, and your next Shred within 6 sec gives you 10 " ..
              "Energy back." },
        { name = "Smoldering Bite",
          text = "Ferocious Bite on your Cinder Wound also deals the wound's next 2-sec hit at once. The wound " ..
              "loses that hit, so it deals the same damage, sooner." },
        { name = "Firestorm Pounce",
          text = "Fire Blast on your Flame Shock target copies its Cinder Wound to up to 3 enemies instead of 1." },
        { name = "Phoenix Claws",
          text = "Pyroblast works in Cat Form. Pyroblast on your Cinder Wound target bursts for 40% of your spell " ..
              "power as Fire damage, once every 8 sec." },
        { name = "Wildfire Swipe",
          text = "Swipe with an enemy that has your Cinder Wound within 8 yards copies half of what is left of it " ..
              "to one more enemy within 8 yards of that one, once every 8 sec." },
        { name = "Ashen Renewal",
          text = "Igniting a Cinder Wound gives you 10 Energy, once every 8 sec." },
        { name = "Flame-Tipped Claws",
          text = "Blazing Strike deals 40% more damage to its target, as extra Fire damage." },
        { name = "Phoenix Scar",
          text = "When a Cinder Wound runs out on a living enemy, it deals 20% of your attack power as Fire damage " ..
              "to it." },
        { name = "Healing Flame",
          text = "Fire Blast on a bleeding enemy while your Rejuvenation is on you heals you for 6% of your maximum " ..
              "health, once every 10 sec." },
        { name = "Burning Rake",
          text = "Rake on your Cinder Wound target makes your next Blazing Strike within 6 sec deal 30% more " ..
              "damage, as extra Fire damage." },
      },
      builds = {
        { name = "The Pyre", mods = { "Cinderclaw", "Smoldering Bite", "Phoenix Scar" },
          text = "One enemy with a stronger Cinder Wound that Bite burns faster and that bursts when it ends." },
        { name = "The Wildfire", mods = { "Wildfire Claws", "Firestorm Pounce", "Flame-Tipped Claws" },
          text = "Flame Shock, then Blazing Strikes that hit several enemies, harder." },
        { name = "The Ember", mods = { "Living Flame", "Ember Rush", "Ashen Renewal" },
          text = "Fire Blast and Shred keep your Energy up and your feet fast." },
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
      core = "Icy Touch, in Cat Form or not (its Frost rune, damage and Frost Fever as usual), lays Frozen Prey on " ..
          "its enemy for 16 sec. Your next Shred or Mangle on that enemy shatters it for 200% of your attack power " ..
          "as Frost damage. Only one enemy carries your Frozen Prey at a time, and each shatter uses it up. If your " ..
          "Rake is on the enemy, the shatter also leaves Frozen Wound: 25% of your attack power as Frost damage " ..
          "over 6 sec, dealt every second. Ferocious Bite on your Frozen Wound deals its next second of damage at " ..
          "once. A Frostbolt (cast out of Cat Form) that hits your Frozen Prey makes its shatter deal 15% more and " ..
          "the Frozen Prey last 2 sec longer, once for each Frozen Prey. Frost Shock (usable in Cat Form) readies " ..
          "your next Claw within 10 sec: it becomes Frostfang Strike, its hit lands again on a second enemy within " ..
          "5 yards, and both take Frostbite, 100% of your attack power as Frost damage over 6 sec, and are slowed " ..
          "by 30% for 6 sec.",
      loop = "Icy Touch and Rake, then Shred or Mangle to shatter the Frozen Prey; Ferocious Bite the Frozen Wound.",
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
          text = "The shatter also hits up to 3 other enemies within 8 yards of its target for 40% of its damage." },
        { name = "Stormfang",
          text = "A shatter while your Lightning Shield is on you also deals 20% of your spell power as Nature " ..
              "damage." },
        { name = "Flamefang",
          text = "Flame Shock works in Cat Form. A shatter on your Flame Shock target also deals 20% of your spell " ..
              "power as Fire damage." },
        { name = "Frozen Wound",
          text = "Frozen Wound deals 100% more damage: 50% of your attack power over 6 sec." },
        { name = "Cold Blood",
          text = "Ferocious Bite on your Frozen Wound also deals 20% of your attack power as Frost damage for each " ..
              "combo point." },
        { name = "Predator's Chill",
          text = "Frostbolt works in Cat Form, and a Frostbolt on your Frozen Prey makes the shatter deal 20% more " ..
              "instead of 15%." },
        { name = "Marked Prey",
          text = "A shatter on your Hunter's Mark target also hits one other enemy within 8 yards for half its " ..
              "damage." },
        { name = "Moonfrost",
          text = "Moonfire works in Cat Form. A shatter on your Moonfire target makes that Moonfire last 2 sec " ..
              "longer, up to 6 sec more for each cast." },
        { name = "Glacial Burst",
          text = "Frost Shock also readies your next Swipe (whichever of Claw or Swipe comes first): it becomes " ..
              "Glacial Burst, 100% of your attack power as Frost damage to up to 8 enemies within 8 yards, each " ..
              "slowed by 50% for 4 sec. It does not shatter Frozen Prey." },
        { name = "Winter's Recovery",
          text = "Shattering Frozen Prey gives you 8 Energy, once every 9 sec." },
        { name = "Lingering Frost",
          text = "Shattering slows the enemy by 30% for 3 sec, and your next Shred within 10 sec deals 30% more " ..
              "damage." },
        { name = "Mending Fang",
          text = "Shattering while your Rejuvenation is on you heals you for 6% of your maximum health, once every " ..
              "10 sec." },
        { name = "Clawing Cold",
          text = "Frostbolt works in Cat Form. Shattering a Frozen Prey your Frostbolt hit makes your next Shred " ..
              "within 6 sec cost 5 less Energy." },
      },
      builds = {
        { name = "The Fang", mods = { "Predator's Fang", "Frozen Wound", "Winter's Recovery" },
          text = "One enemy: a bigger shatter, a deadlier Frozen Wound, and Energy back." },
        { name = "The Pack", mods = { "Glacial Claws", "Marked Prey", "Glacial Burst" },
          text = "Each shatter also hits the enemies around your target, and Swipe freezes the pack." },
        { name = "The Frostcaller", mods = { "Stormfang", "Predator's Chill", "Clawing Cold" },
          text = "Frostbolt the Frozen Prey first, then shatter it for more." },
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
      core = "Blood Boil becomes Crimson Communion: 20 Rage instead of a Blood rune, a 6 sec cooldown. It links up " ..
          "to 5 enemies it hits to you for 10 sec: your selected enemy first, then the nearest. A new link past 5 " ..
          "replaces your oldest (never your selected enemy). Blood Reclamation: in combat, 22.5% of all the damage " ..
          "you deal to linked enemies heals you, gathered and healed once a second (at most 9% of your maximum " ..
          "health each second). Blood Strike on a linked enemy also deals Crimson Strike to it, 55% of your attack " ..
          "power as Shadow damage, and, once every 2 sec, sends a Communion Pulse: 30% of your attack power as " ..
          "Shadow damage to every other linked enemy within 20 yards. Blood Strike on a linked enemy with your " ..
          "Corruption makes it last 1 sec longer (up to 4 sec more), once every 2 sec. Death Strike becomes " ..
          "Sanguine Recall (18 sec cooldown, free, off the global cooldown; needs a linked enemy within 20 yards): " ..
          "each linked enemy in range takes 30% of your attack power as Shadow damage, and you get an absorb of 9% " ..
          "of your maximum health, plus 1.5% for each linked enemy past the first (15% at most), for 5 sec. NPC " ..
          "attacks never critically strike you, and your taunt (Taunt, Growl, Dark Command or Righteous Defense) " ..
          "becomes Challenge (free, 30 yards, 8 sec cooldown).",
      loop = "Crimson Communion to link the pack, Blood Strike a linked enemy, Sanguine Recall before a big hit.",
      spells = {
        ["Death Strike"] = "Becomes Sanguine Recall.",
        ["Blood Boil"] = "Crimson Communion: links up to 5 enemies it hits to you for 10 sec. Costs 20 Rage and " ..
            "has a 6 sec cooldown instead of its Blood rune.",
        ["Blood Strike"] = "On a linked enemy: Crimson Strike, 55% of your attack power as Shadow damage, and a " ..
            "pulse of 30% of your attack power as Shadow damage to the other links, once every 2 sec.",
      },
      mods = {
        { name = "Sovereign Bond",
          text = "Your selected enemy deals you 5% less damage while it is linked and within 20 yards of you." },
        { name = "Bloodbound Court",
          text = "Crimson Communion links up to 8 enemies instead of 5, and the rune's own damage to linked enemies " ..
              "is 12% higher." },
        { name = "Long Veins",
          text = "Links last 15 sec instead of 10 and reach 30 yards instead of 20, and Crimson Strike deals 80% of " ..
              "your attack power instead of 55%." },
        { name = "Corrupt Communion",
          text = "Crimson Communion also puts your Corruption on one enemy it links (your selected enemy first), " ..
              "once every 18 sec." },
        { name = "Thorned Communion",
          text = "Mangle (Bear) on a linked enemy also deals Crimson Strike and sends a Communion Pulse, as Blood " ..
              "Strike does (sharing its once every 2 sec)." },
        { name = "Crimson Feast",
          text = "Blood Reclamation heals you for 27% of the damage instead of 22.5%." },
        { name = "Arterial Echo",
          text = "Blood Strike on a linked enemy also deals 35% of your attack power as Shadow damage to it over 4 " ..
              "sec. A new one adds what the last had left, up to twice a fresh one." },
        { name = "Shared Weakness",
          text = "Enemies hit by your Communion Pulse deal you 8% less magic damage for 4 sec." },
        { name = "Rending Communion",
          text = "When Blood Strike on a linked enemy sends a Communion Pulse, that enemy also takes 25% of your " ..
              "attack power as Physical damage if it has your Rend." },
        { name = "Earthbound Blood",
          text = "When Blood Strike on a linked enemy sends a Communion Pulse while your Earth Shield is on you, " ..
              "you get an absorb of 3% of your maximum health for 4 sec, once every 6 sec." },
        { name = "Coagulated Throne",
          text = "Sanguine Recall's absorb starts at 15% of your maximum health instead of 9%, up to 21% instead of " ..
              "15%." },
        { name = "Rapid Recall",
          text = "Sanguine Recall's cooldown is 14 sec instead of 18." },
        { name = "Blood for Blood",
          text = "Sanguine Recall deals 45% of your attack power to each link instead of 30%, and heals you for 6% " ..
              "of your maximum health." },
        { name = "Death's Recall",
          text = "Death Coil on a linked enemy takes 2 sec off Sanguine Recall's cooldown, once every 8 sec." },
        { name = "Holy Communion",
          text = "Your Holy Shock healing you while you have a linked enemy gives you an absorb of 6% of your " ..
              "maximum health for 4 sec, once every 10 sec." },
      },
      builds = {
        { name = "Boss Anchor", mods = { "Sovereign Bond", "Crimson Feast", "Coagulated Throne" },
          text = "Hold one big enemy: it hits you less, you heal more from it, and Recall absorbs more." },
        { name = "Distributed Suppression", mods = { "Bloodbound Court", "Shared Weakness", "Rapid Recall" },
          text = "Link up to 8 enemies, weaken their spells on you, and Recall more often." },
        { name = "Mobile Recovery", mods = { "Long Veins", "Arterial Echo", "Blood for Blood" },
          text = "Longer, farther links, extra Shadow damage over time, and healing from each Recall." },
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
      core = "Stoneskin Totem becomes Worldheart Totem (6 sec cooldown): a totem that follows 4 yards behind you " ..
          "for 30 min. While it is out and you have a shield equipped, you have Worldguard: 8% less damage taken " ..
          "and 200% more threat. Each Earth, Flame or Frost Shock also gives the totem a command that acts around " ..
          "it. Earth Shock: you get an absorb of 9% of your maximum health for 4 sec. Flame Shock: up to 5 enemies " ..
          "within 8 yards of it take 40% of your attack power as Fire damage. Frost Shock: a Frost hold on up to 8 " ..
          "enemies within 10 yards of it for 12 sec; they are slowed by 35% and deal you 6% less damage, plus 1% " ..
          "for each enemy held (12% at most). Stormstrike repeats your last command (if given within 10 sec) at 60% " ..
          "strength, once every 6 sec. Lava Lash, with the totem within 20 yards, lays a magma line from you to it " ..
          "for 4 sec: each second, up to 5 enemies on the line take 20% of your attack power as Fire damage. " ..
          "Totemic Recall becomes Place Worldheart (8 sec cooldown): the totem jumps to your target within 20 yards " ..
          "(or to you) and stays there for 6 sec. NPC attacks never critically strike you, and your taunt becomes " ..
          "Challenge (free, 30 yards, 8 sec cooldown).",
      loop = "Worldheart Totem and a shield; Frost Shock to hold the pack, other Shocks between; Stormstrike to " ..
          "repeat.",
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
          text = "Earth Shock's absorb is 15% of your maximum health instead of 9% (9% from a repeat)." },
        { name = "Flame Dominion",
          text = "Flame Shock's command deals 60% of your attack power instead of 40% and heals you for 6% of your " ..
              "maximum health plus 1.5% for each enemy it hits. A repeat gives 60% of that." },
        { name = "Winter Command",
          text = "The Frost hold makes enemies deal you 9% less instead of 6% (plus 1% for each enemy held) and " ..
              "slows them by 45% instead of 35%. A repeat gives 60% of that." },
        { name = "Bloodstone Command",
          text = "Blood Strike within 6 sec of Earth Shock's command gives you an absorb of 6% of your maximum " ..
              "health for 4 sec, once for each command." },
        { name = "Judgment of the Elements",
          text = "Judgment repeats your last command (if given within 10 sec) at half strength, once every 8 sec." },
        { name = "Deepstone Heart",
          text = "Worldguard reduces damage taken by 11% instead of 8%. It still needs a shield equipped." },
        { name = "Wide Communion",
          text = "Your commands reach 12 yards from the totem, Flame Shock's hits up to 8 enemies, and the Frost " ..
              "hold grows by 1.6% for each enemy held instead of 1% (9.6% at most)." },
        { name = "Striding Heart",
          text = "Place Worldheart's cooldown is 5 sec instead of 8, and placing the totem makes you move 25% " ..
              "faster for 3 sec; meanwhile enemies in your Frost hold deal you 10% less." },
        { name = "Consecrated Heart",
          text = "Standing in your Consecration while Worldguard is up gives you an absorb of 6% of your maximum " ..
              "health for 4 sec, once every 8 sec." },
        { name = "Earthen Communion",
          text = "Your Earth Shield healing you while Worldguard is up makes your next Shock's command within 6 sec " ..
              "20% stronger, once every 8 sec." },
        { name = "Resonant Strikes",
          text = "Lava Lash also repeats your last command at 60% strength, and repeats from Stormstrike and Lava " ..
              "Lash can come once every 4 sec instead of 6." },
        { name = "Molten Causeway",
          text = "Magma Lash's line deals 30% of your attack power each second instead of 20% and is 5 yards wide " ..
              "instead of 3." },
        { name = "Stoneblood Lash",
          text = "Lava Lash heals you for 4.5% of your maximum health, once every 4 sec." },
        { name = "Thunderheart",
          text = "Thunder Clap repeats your last command (if given within 10 sec) at half strength, once every 8 " ..
              "sec." },
        { name = "Runic Renewal",
          text = "Death Coil while Worldguard is up heals you for 90% of your spell power (at most 6% of your " ..
              "maximum health), once every 8 sec." },
      },
      builds = {
        { name = "Earth Bulwark", mods = { "Earthen Command", "Deepstone Heart", "Resonant Strikes" },
          text = "Bigger Earth Shock absorbs, stronger Worldguard, and more frequent repeats." },
        { name = "Elemental Pack", mods = { "Flame Dominion", "Wide Communion", "Molten Causeway" },
          text = "Flame Shock burns and heals harder, every command reaches farther, and the magma line hits " ..
              "harder." },
        { name = "Winter Pursuit", mods = { "Winter Command", "Striding Heart", "Stoneblood Lash" },
          text = "A stronger Frost hold, a totem you move often, and healing from Lava Lash." },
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
      core = "Summon Voidwalker becomes Bind: Voidwalker (2 sec cast, 10 sec cooldown). It binds a Voidwalker to " ..
          "you as Covenant Armor until you cast it again (not in Bear, Dire Bear or Metamorphosis form; summoning a " ..
          "pet ends it): 50% more armor, plus 2,500 armor at level 60 (less below), 15% more maximum health and " ..
          "200% more threat. Armor past the cap: armor normally stops helping once it blocks 75% of an attack; " ..
          "while bound, each 1,000 armor beyond that makes you take 0.8% less physical damage (10% at most). While " ..
          "bound, Searing Pain becomes Covenant Lash (instant, 10 yards, 8% of base mana): 80% of your spell power " ..
          "as Shadowflame damage, with 100% more threat. If you know Drain Life, it becomes Soul Siphon (3 sec " ..
          "channel, 20 yards, 6% of base mana, 15 sec cooldown; you move at 70% speed while channeling): each " ..
          "second, 45% of your spell power as Shadow damage and a heal of 3.75% of your maximum health. Its target " ..
          "is Hollowed for 15 sec: it deals you 16% less damage. Shadow Ward becomes Dark Intercession (30 sec " ..
          "cooldown): 15% less damage taken for 6 sec, and meanwhile Covenant Lash also hits up to 4 other enemies " ..
          "within 6 yards of its target for 50% of its damage. Your Curse of Weakness makes its target deal you 6% " ..
          "less physical damage, your Curse of Tongues 6% less magic damage. NPC attacks never critically strike " ..
          "you.",
      loop = "Bind your Voidwalker; Covenant Lash for threat, Soul Siphon to heal; Dark Intercession before a big " ..
          "hit.",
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
          text = "Armor past the cap counts for more: 1.6% less physical damage for each 1,000 instead of 0.8% (18% " ..
              "at most instead of 10%)." },
        { name = "Nether Insulation",
          text = "While bound, you take 18% less magic damage." },
        { name = "Hungry Covenant",
          text = "Covenant Lash gives you back 1% of your base mana and heals you for 1.5% of your maximum health, " ..
              "once every 2 sec." },
        { name = "Blood Pact",
          text = "While bound, Blood Strike gives you an absorb of 6% of your maximum health for 4 sec, once every " ..
              "8 sec." },
        { name = "Earthen Pact",
          text = "While bound, your own Earth Shield healing you also gives you an absorb of 3% of your maximum " ..
              "health for 4 sec, once every 8 sec." },
        { name = "Deep Extraction",
          text = "Soul Siphon heals you for 6.75% of your maximum health each second instead of 3.75%." },
        { name = "Siphoning Ward",
          text = "Each second of Soul Siphon also gives you an absorb of 3% of your maximum health for 3 sec, added " ..
              "to what is left of it, up to 9%." },
        { name = "Unfettered Drain",
          text = "Soul Siphon no longer slows you and reaches 30 yards instead of 20, and its target deals you 20% " ..
              "less instead of 16%." },
        { name = "Corrupted Drain",
          text = "Soul Siphon on your Corruption target deals 15% more, heals 1.5% more each second, and makes that " ..
              "Corruption last 1 sec longer each second (up to 6 sec more)." },
        { name = "Frostbound Siphon",
          text = "Soul Siphon on your Frost Fever target also deals 10% of your spell power as Frost damage and " ..
              "heals 0.75% more each second." },
        { name = "Guardian Manifest",
          text = "Dark Intercession reduces damage taken by 22% instead of 15%." },
        { name = "Legion's Rebuke",
          text = "During Dark Intercession, Covenant Lash hits up to 7 other enemies for 75% of its damage, instead " ..
              "of 4 for 50%." },
        { name = "Frequent Petition",
          text = "Dark Intercession's cooldown is 24 sec instead of 30, and it heals you for 6% of your maximum " ..
              "health." },
        { name = "Judgment of the Void",
          text = "While bound, Judgment during Dark Intercession lashes its target for 25% of your spell power as " ..
              "Shadowflame damage, with extra threat, once every 6 sec." },
        { name = "Blood Intercession",
          text = "While bound, Blood Boil takes 2 sec off Dark Intercession's cooldown and gives you an absorb of " ..
              "3% of your maximum health for 4 sec, once every 8 sec." },
      },
      builds = {
        { name = "Physical Pact", mods = { "Abyssal Plate", "Deep Extraction", "Guardian Manifest" },
          text = "More from high armor, bigger Soul Siphon heals, and a stronger Dark Intercession." },
        { name = "Magic Endurance", mods = { "Nether Insulation", "Siphoning Ward", "Frequent Petition" },
          text = "Less magic damage, absorbs from Soul Siphon, and Dark Intercession more often." },
        { name = "Lashing Pack Tank", mods = { "Hungry Covenant", "Unfettered Drain", "Legion's Rebuke" },
          text = "Covenant Lash heals you, Soul Siphon works on the move, and Dark Intercession lashes up to 8 " ..
              "enemies." },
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
      core = "A Shadow Bolt that hits your Corruption target opens a Hungering Rift on that enemy (its host) for 6 " ..
          "sec. Up to 3 Rifts can be open at once, each on a different enemy; a fourth closes the oldest. Every 2 " ..
          "sec each Rift lashes: its host takes 25% of your Shadow spell power as Shadow damage, and every other " ..
          "enemy with your Corruption within 8 yards of it takes 30% of that. A lash deals 5% more to an enemy for " ..
          "each of your damage over time effects on it (up to 5, so 25% more). A 6 sec Rift lashes 3 times. Shadow " ..
          "Bolt on a Rift's host renews the Rift and makes its next lash deal 20% more. Death Coil that hits your " ..
          "Corruption target opens or renews a Rift there. Seed of Corruption's explosion opens or renews a Rift on " ..
          "the enemy you seeded, and puts your Corruption on every enemy it hits that lacks it. While you channel " ..
          "Drain Soul on a Rift's host, that Rift lashes every 1.5 sec.",
      loop = "Corruption and your other damage over time, Shadow Bolt to open a Rift; in a pack, Seed of " ..
          "Corruption.",
      mods = {
        { name = "Devouring Maw",
          text = "Lashes deal 60% more to their host." },
        { name = "Gaping Maw",
          text = "Lashes hit your other Corruption targets within 12 yards instead of 8, for 50% of the host's " ..
              "damage instead of 30%." },
        { name = "Brood Maw",
          text = "Seed of Corruption exploding on an enemy that already hosts your Rift makes that Rift lash at " ..
              "once, as an extra lash; its 2 sec rhythm goes on." },
        { name = "Hellmaw",
          text = "Each enemy a lash hits that carries your Immolate also takes 20% of your Fire spell power as Fire " ..
              "damage." },
        { name = "Haunted Maw",
          text = "Lashes deal 60% more to a host carrying your Haunt and make that Haunt last 1 sec longer (up to 4 " ..
              "sec more for each Haunt)." },
        { name = "Lingering Rift",
          text = "Rifts last 8 sec instead of 6, so each lashes 4 times." },
        { name = "Open Wound",
          text = "A Rift stays where it opened and lashes its host only while the host is within 20 yards of that " ..
              "spot. Each lash in a row deals 15% more than the last (45% more at most)." },
        { name = "Fourth Mouth",
          text = "Up to 4 Rifts can be open at once instead of 3." },
        { name = "Painful Anchoring",
          text = "Lashes deal 30% more to enemies carrying your Shadow Word: Pain." },
        { name = "Seeded Ground",
          text = "A new Rift that Seed of Corruption opens lashes at once." },
        { name = "Lingering Torment",
          text = "Each lash also deals 50% of its damage again as Shadow damage over 6 sec to every enemy it hits." },
        { name = "Last Gasp",
          text = "Every third lash of a Rift erupts for 27% of your spell power on up to 5 enemies within 8 yards " ..
              "of its host. If the host dies before then, it erupts for half." },
        { name = "Endless Appetite",
          text = "Each lash makes its Rift last 1 sec longer (up to 4 sec more for each Rift). When the host dies, " ..
              "the Rift moves to another of your Corruption targets within 15 yards." },
        { name = "Doom Echo",
          text = "Every third lash of a Rift also deals 60% of your spell power as Shadow damage to each enemy it " ..
              "hits that carries your Curse of Agony." },
        { name = "Collapsing Rift",
          text = "When a Rift closes because it runs out or a new one replaces it, it collapses for 27% of your " ..
              "spell power on its host and on every Corruption target within 8 yards." },
      },
      builds = {
        { name = "The Glutton", mods = { "Devouring Maw", "Open Wound", "Lingering Torment" },
          text = "One enemy: bigger lashes that grow each time and leave damage over time behind." },
        { name = "The Many-Mouthed", mods = { "Gaping Maw", "Fourth Mouth", "Endless Appetite" },
          text = "Corruption on the whole pack, 4 Rifts, and Rifts that last longer and move on." },
        { name = "The Brood", mods = { "Brood Maw", "Seeded Ground", "Last Gasp" },
          text = "Seed of Corruption opens Rifts that lash at once and erupt on the crowd." },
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
      core = "Howling Blast marks each enemy it hits (up to 5) with Northwind for 18 sec. Every second, the " ..
          "Northwind gale deals 7% of your attack power as Frost damage to each marked enemy. Obliterate or Frost " ..
          "Strike on a marked enemy gives you a stack of Gale Force (20 sec, up to 5); Icy Touch on a marked enemy " ..
          "gives 2. Each stack makes the gale deal 8% more (40% more at 5). Frost Strike on a marked enemy also " ..
          "deals 12% of your attack power as Frost damage. Obliterate on a marked enemy while you have 5 stacks " ..
          "unleashes the Howling Storm instead: 100% of your attack power as Frost damage to every marked enemy, " ..
          "and your Gale Force is used up. Chains of Ice on a marked enemy freezes the ground under it for 4 sec " ..
          "(one patch at a time): each second, up to 3 enemies within 6 yards of it take 10% of your attack power " ..
          "or spell power, whichever is higher, as Frost damage. The gale and the storm grow with your Frost damage " ..
          "bonuses.",
      loop = "Howling Blast to mark the pack, Obliterate and Frost Strike for Gale Force, Obliterate at 5 for the " ..
          "storm.",
      mods = {
        { name = "Glacial Edge",
          text = "The gale deals 25% more damage." },
        { name = "Rimeblade",
          text = "Obliterate on a marked enemy also deals 40% of your attack power as Frost damage to it, and half " ..
              "that to up to 2 enemies in a line behind it." },
        { name = "Winter's Reach",
          text = "Obliterate and Frost Strike give 2 stacks of Gale Force instead of 1." },
        { name = "Eye of the Storm",
          text = "The Howling Storm deals 60% more damage." },
        { name = "Rime Shards",
          text = "Each second, the gale also hits one other enemy within 5 yards of each marked enemy for 30% of " ..
              "the gale's damage to it." },
        { name = "Sharpened Wind",
          text = "Icy Touch on a marked enemy gives 4 stacks of Gale Force instead of 2." },
        { name = "Frozen Ground",
          text = "The frozen ground from Chains of Ice deals 50% more damage and slows its enemies by 25%." },
        { name = "Winter's Return",
          text = "Frost Strike's extra Frost damage on a marked enemy is 24% of your attack power instead of 12%." },
        { name = "Horn of the North",
          text = "Horn of Winter deals 30% of your attack power as Frost damage to every marked enemy and gives you " ..
              "2 stacks of Gale Force." },
        { name = "Decaying Ice",
          text = "The gale deals 40% more damage to enemies standing in your Death and Decay." },
        { name = "Northern Endurance",
          text = "The Howling Storm makes you move 10% faster for 5 sec, and your next Frost Strike within 6 sec " ..
              "deals 50% more damage." },
        { name = "Icy Wound",
          text = "The Howling Storm also deals 30% of its damage again to each enemy as Frost damage over 6 sec." },
        { name = "Cold Recovery",
          text = "After the Howling Storm you keep 1 stack of Gale Force instead of none." },
        { name = "Winter's Mending",
          text = "After the Howling Storm, your next Death Strike within 6 sec heals 30% more." },
        { name = "Glacial Flow",
          text = "The gale deals 50% more damage to enemies carrying your Frost Fever." },
      },
      builds = {
        { name = "The Blizzard", mods = { "Winter's Reach", "Horn of the North", "Icy Wound" },
          text = "Build Gale Force fast for Howling Storm after Howling Storm on the pack." },
        { name = "The Whiteout", mods = { "Glacial Edge", "Decaying Ice", "Cold Recovery" },
          text = "A stronger gale that never fully calms." },
        { name = "The Frost Striker", mods = { "Eye of the Storm", "Winter's Return", "Glacial Flow" },
          text = "A bigger Howling Storm and harder Frost Strikes on one enemy." },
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
      core = "Aimed Shot becomes Trueshot: a 1.5 sec cast you must stand still for (haste shortens it; moving " ..
          "cancels it at no cost), with Aimed Shot's cost and a 10 sec cooldown. Each Steady Shot and Arcane Shot " ..
          "that hits gives you 1 Aim (up to 5; it lasts 20 sec, and each new one renews it). Each Steady Shot also " ..
          "takes 1 sec off Trueshot's cooldown. Trueshot uses up all your Aim: a shot for 100% of your ranged " ..
          "weapon damage plus 70% of your ranged attack power, plus 25% of your ranged attack power for each Aim " ..
          "used, as Physical damage (it can critically strike; armor reduces it). It then pierces up to 4 enemies " ..
          "in a 15 yard line behind its target for 20% of its damage. On your Hunter's Mark target it leaves " ..
          "Exposed Target for 6 sec: your next Arcane Shot or Chimera Shot on it deals 20% more. Multi-Shot makes " ..
          "your next Trueshot within 8 sec pierce a wider line for 20% more; Silencing Shot makes it also deal 30% " ..
          "of your ranged attack power as Arcane damage to its target.",
      loop = "Steady Shot and Arcane Shot for Aim; stand still and Trueshot whenever it is ready.",
      mods = {
        { name = "Piercing Shot",
          text = "Trueshot's pierce deals 40% of its damage instead of 20%." },
        { name = "Wide Trajectory",
          text = "Trueshot always pierces the wider line, as after Multi-Shot, hits up to 6 enemies behind its " ..
              "target instead of 4, and the pierced take 50% more." },
        { name = "Marked Ricochet",
          text = "Trueshot on your Hunter's Mark target also bounces to up to 2 other enemies within 8 yards of it " ..
              "for 30% of its damage." },
        { name = "Scattered Aim",
          text = "Multi-Shot gives 2 Aim for each enemy it hits besides your target (4 at most), and you can hold " ..
              "up to 7 Aim instead of 5." },
        { name = "Arcane Calibration",
          text = "Silencing Shot's extra Arcane damage also hits every enemy Trueshot pierces, for 75% of your " ..
              "ranged attack power each." },
        { name = "Perfect Shot",
          text = "Trueshot deals 25% more to its target." },
        { name = "Marked Weakness",
          text = "Exposed Target lasts for your next 2 Arcane Shots or Chimera Shots on that enemy, and each deals " ..
              "60% more instead of 20%." },
        { name = "Arcane Arrow",
          text = "Silencing Shot's extra Arcane damage is 110% of your ranged attack power instead of 30%." },
        { name = "Venom Arrow",
          text = "Trueshot on your Serpent Sting target also deals 40% of your ranged attack power as Nature " ..
              "damage." },
        { name = "Steady Aim",
          text = "Trueshot takes 2.5 sec to cast instead of 1.5, but each Aim adds 45% of your ranged attack power " ..
              "instead of 25%." },
        { name = "Deadeye",
          text = "Trueshot has 6% more critical strike chance for each Aim it uses (30% at 5)." },
        { name = "Executioner",
          text = "Trueshot deals 50% more to an enemy below 35% health." },
        { name = "Follow-Up Shot",
          text = "After Trueshot, your next Arcane Shot within 6 sec deals 35% more and gives 2 more Aim." },
        { name = "Steady Recovery",
          text = "After Trueshot, your next 2 Steady Shots within 15 sec cast 50% faster, and each takes 2 sec off " ..
              "Trueshot's cooldown instead of 1." },
        { name = "Quick Recovery",
          text = "Trueshot makes Arcane Shot ready to use again at once, and Arcane Shot gives 2 Aim instead of 1." },
      },
      builds = {
        { name = "The Sniper", mods = { "Marked Ricochet", "Perfect Shot", "Follow-Up Shot" },
          text = "Build Aim, then one big Trueshot that also bounces to nearby enemies." },
        { name = "The Line Breaker", mods = { "Piercing Shot", "Steady Aim", "Deadeye" },
          text = "Slow, heavy Trueshots that crit often and hit every enemy in the line hard." },
        { name = "The Arcane Marksman", mods = { "Arcane Calibration", "Arcane Arrow", "Quick Recovery" },
          text = "Silencing Shot before Trueshot adds big Arcane damage to everything it hits." },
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
      core = "Holy Shock, Power Word: Shield and Renew place a Scarlet Echo on their target for 15 sec. You can " ..
          "have 4 Echoes out at once; a fifth replaces your oldest. Your next Holy Light, Flash of Light, Flash " ..
          "Heal or Greater Heal releases every Echo you have within 40 yards: each Echoed ally is healed again for " ..
          "45% of that heal, and the Echo is gone. Each Echo released gives you a Benediction (30 sec, up to 5). " ..
          "With 5, your next of those heals also sets off a Crimson Burst, using all 5: up to 5 injured allies " ..
          "within 15 yards of its target are healed for 120% of it. Judgement on an enemy places an Echo on your " ..
          "Beacon of Light's ally.",
      loop = "Echo up to 4 allies with your instants, then one big heal releases them; at 5 Benediction, a Crimson " ..
          "Burst.",
      mods = {
        { name = "Verdant Embrace",
          text = "Binding Heal or Divine Favor becomes Verdant Embrace (12 sec cooldown): leap to an ally, heal " ..
              "them for 350% of your spell power, and place an Echo on them." },
        { name = "Resonant Echo",
          text = "Released Echoes heal for 60% of the releasing heal instead of 45%." },
        { name = "Scarlet Bloom",
          text = "Renew (or Reversion) also plants a Bloom on its ally for as long as it lasts. Your next Holy " ..
              "Light, Flash of Light, Flash Heal or Greater Heal on that ally opens it: the most injured other ally " ..
              "within 10 yards is healed for 100% of your spell power." },
        { name = "Holy Resonance",
          text = "Holy Shock also places an Echo on your Beacon of Light's ally." },
        { name = "Prayerful Echo",
          text = "Each ally your Prayer of Mending lands on gets an Echo." },
        { name = "Reversion",
          text = "Renew becomes Reversion: it heals an ally for 25% of your spell power every 2 sec for 12 sec, " ..
              "twice as often while they are below half health. It places an Echo, as Renew does." },
        { name = "Echo Chamber",
          text = "When you release your Echoes, one of them heals but stays in place to be released again, once " ..
              "every 8 sec." },
        { name = "Lifebinder's Vow",
          text = "An Echo on your Beacon of Light's ally heals for 90% of the releasing heal instead of 45%." },
        { name = "Lingering Light",
          text = "Each released Echo also heals its ally for another 20% of its heal over 4 sec." },
        { name = "Circle of Petals",
          text = "Circle of Healing places an Echo on up to 2 of the allies it heals." },
        { name = "Dream Breath",
          text = "Prayer of Healing becomes Dream Breath: a 2 sec cast that heals up to 5 other allies in a 15 yard " ..
              "cone in front of you for 80% of your spell power, plus 30% of that over 6 sec. With 5 Benediction it " ..
              "uses them up, heals 4.5 times as much, and places an Echo on everyone it heals." },
        { name = "Spiritbloom",
          text = "Greater Heal or Holy Light becomes Spiritbloom: a 2.5 sec cast that heals an ally for 200% of " ..
              "your spell power and the 3 most injured allies within 15 yards for half that. It counts as the heal " ..
              "it replaces. With 5 Benediction, the 3 others get the full heal and the Crimson Burst still goes " ..
              "off." },
        { name = "Temporal Anomaly",
          text = "Reaching 5 Benediction sends a bubble drifting 20 yards ahead of you over 6 sec: each ally it " ..
              "touches gets an absorb of 20% of your spell power, and the first one gets an Echo." },
        { name = "Stasis",
          text = "Reaching 5 Benediction makes your next 2 Holy Light, Flash of Light, Flash Heal or Greater Heal " ..
              "within 10 sec instant." },
        { name = "Crimson Absolution",
          text = "The Crimson Burst heals 25% more and removes one harmful magic effect or disease from each ally " ..
              "it heals." },
      },
      builds = {
        { name = "Holy Paladin", mods = { "Holy Resonance", "Lifebinder's Vow", "Spiritbloom" },
          text = "Holy Shock and Judgement keep an Echo on your Beacon ally, and Holy Light releases it at 90%." },
        { name = "Holy Priest", mods = { "Prayerful Echo", "Reversion", "Dream Breath" },
          text = "Prayer of Mending spreads Echoes, and Dream Breath at 5 Benediction heals big and Echoes " ..
              "everyone." },
        { name = "Preservation", mods = { "Scarlet Bloom", "Reversion", "Temporal Anomaly" },
          text = "Reversion plants Blooms that heal a second ally, and a bubble shields the group at 5 Benediction." },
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
      core = "Rejuvenation stacks up to 3 times on one ally. Cast on an ally who has your Rejuvenation, it adds a " ..
          "Second, then a Third Rejuvenation: each extra one heals every 3 sec for half again as much as your " ..
          "Rejuvenation does, for 15 sec. Cast on an ally with all 3 (a full stack), it renews them all. It seeks " ..
          "the injured: cast on an ally at 90% health or more, the new stack goes instead to the most injured ally " ..
          "within 30 yards of them who has fewer than 3; cast on a full stack, it renews that stack and also adds a " ..
          "stack to that ally. Swiftmend heals 20% more for each extra Rejuvenation on its target, and the extra " ..
          "ones stay (your own Rejuvenation is used up as usual). Wild Growth adds a stack to up to 2 of the allies " ..
          "it heals who have your Rejuvenation.",
      loop = "Stack Rejuvenation on whoever takes the hits, let it seek the injured, Swiftmend a full stack.",
      mods = {
        { name = "Deep Roots",
          text = "Your extra Rejuvenations heal 20% more." },
        { name = "Fourfold Grove",
          text = "Rejuvenation stacks up to 4 times instead of 3 (a Fourth Rejuvenation)." },
        { name = "Heartwood",
          text = "Your own Rejuvenation heals 25% more for each extra Rejuvenation on its ally." },
        { name = "Nourishing Grove",
          text = "Nourish heals 8% more for each of your Rejuvenations on its target, and on a full stack it renews " ..
              "them all, your own too." },
        { name = "Thorned Grove",
          text = "Extra Rejuvenations you add to an ally with your Thorns heal 25% more." },
        { name = "Wild Seeding",
          text = "Wild Growth adds a stack to up to 4 allies instead of 2." },
        { name = "Evergreen",
          text = "Your Rejuvenations, your own and the extra ones, last 18 sec instead of 15." },
        { name = "Lifebound",
          text = "When your Lifebloom blooms, it renews a full stack on its ally (your own Rejuvenation too), or " ..
              "else adds a stack, or puts your Rejuvenation on them if they have none." },
        { name = "Tranquil Grove",
          text = "Tranquility adds a stack to each ally it heals who has your Rejuvenation, once every 8 sec for " ..
              "each ally." },
        { name = "Quickening Grove",
          text = "Swiftmend on a full stack does not use up your own Rejuvenation there." },
        { name = "Verdant Swiftmend",
          text = "Swiftmend heals 40% more for each extra Rejuvenation instead of 20%." },
        { name = "Overgrowth",
          text = "Swiftmend on a full stack also heals up to 4 injured allies within 10 yards for 50% of its heal." },
        { name = "Grove Shelter",
          text = "When you fill an ally's stack or renew a full one, they get an absorb of 60% of your spell power " ..
              "for 6 sec, once every 12 sec for each ally." },
        { name = "Wild Bloom",
          text = "Wild Growth heals 15% more on an ally for each of your Rejuvenations on them." },
        { name = "Innervating Grove",
          text = "Innervate on an ally with your Rejuvenation fills their stack at once." },
      },
      builds = {
        { name = "The Deep Grove", mods = { "Fourfold Grove", "Evergreen", "Verdant Swiftmend" },
          text = "Four Rejuvenations on each ally, lasting longer, then a big Swiftmend." },
        { name = "The Wild Garden", mods = { "Deep Roots", "Wild Seeding", "Overgrowth" },
          text = "Wild Growth spreads stacks, and Swiftmend splashes healing on allies nearby." },
        { name = "The Patient Root", mods = { "Heartwood", "Quickening Grove", "Grove Shelter" },
          text = "Full stacks that heal more, survive Swiftmend and bring an absorb." },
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
      core = "Shield Block raises an Iron Bulwark around you for 14 sec: a shield that absorbs damage from every " ..
          "side, up to 60% of your maximum health. Each attack you block while it holds heals you for 1.2% of your " ..
          "maximum health. Shield Slam takes 5 sec off Shield Block's cooldown, Revenge 3 sec and Devastate 2 sec. " ..
          "Your first Shield Slam within those 14 sec releases the Iron impact: 20% of that Shield Slam's damage " ..
          "plus everything the bulwark has absorbed (that part at most 150% of your attack power), dealt to its " ..
          "target and every enemy within 8 yards of you. The bulwark stays up. The impact heals you for 10.5% of " ..
          "your maximum health for each enemy it hits (counted as at least 2 and at most 8: 21% to 84%). Before " ..
          "that Shield Slam, Revenge makes the impact 20% stronger, Devastate 15% stronger, and Thunder Clap makes " ..
          "it reach 10 yards.",
      loop = "Shield Block, block and Revenge while the bulwark holds, then Shield Slam to release the impact.",
      mods = {
        { name = "Crushing Reprisal",
          text = "The Iron impact deals 30% more damage." },
        { name = "Wide Reckoning",
          text = "The Iron impact deals 30% more damage to every enemy it hits other than its first target." },
        { name = "Immovable",
          text = "The Iron impact is released when the bulwark ends (time runs out or its shield breaks) instead of " ..
              "on Shield Slam, for 25% more. Shield Slam in the bulwark still adds 20% of its damage." },
        { name = "Shockwave Reckoning",
          text = "Shockwave in the bulwark releases the Iron impact once more, at 60% of its damage and 25% of its " ..
              "healing (once per bulwark)." },
        { name = "Concussive Reckoning",
          text = "Concussion Blow in the bulwark makes the Iron impact also deal 25% of your attack power to its " ..
              "first target." },
        { name = "Retaliation",
          text = "Revenge makes the Iron impact 40% stronger instead of 20%." },
        { name = "Shaking Ground",
          text = "After Thunder Clap, the Iron impact reaches 12 yards instead of 10." },
        { name = "Sundering Force",
          text = "Devastate makes the Iron impact 30% stronger instead of 15%." },
        { name = "Vengeful Devastation",
          text = "Devastate in the bulwark also makes your next Revenge deal 20% more damage." },
        { name = "Rending Impact",
          text = "Enemies the Iron impact hits that carry your Rend also bleed for 30% of the impact's damage over " ..
              "6 sec." },
        { name = "Fortified Bulwark",
          text = "The Iron Bulwark absorbs 20% more (up to 72% of your maximum health)." },
        { name = "Shielded Advance",
          text = "Shield Slam gives you 20% movement speed and a shield that absorbs 3.6% of your maximum health, " ..
              "both for 4 sec." },
        { name = "Commanding Force",
          text = "The Iron impact causes 60% more threat, and the enemies it hits deal you 4% less damage for 6 " ..
              "sec." },
        { name = "Last Bastion",
          text = "Revenge in the bulwark heals you for 1.5% of your maximum health for each enemy within 8 yards of " ..
              "you (12% at most)." },
        { name = "Wall of Iron",
          text = "The Iron impact also heals you for 6% of your maximum health (15% while Shield Wall is on you), " ..
              "once every 10 sec." },
      },
      builds = {
        { name = "The Anvil", mods = { "Immovable", "Retaliation", "Fortified Bulwark" },
          text = "Let the bulwark soak hits, then release a stronger impact when it ends." },
        { name = "The Earthshaker", mods = { "Wide Reckoning", "Shaking Ground", "Commanding Force" },
          text = "Thunder Clap to widen the impact and hold a whole group of enemies on you." },
        { name = "The Iron Wall", mods = { "Crushing Reprisal", "Sundering Force", "Wall of Iron" },
          text = "Devastate and Shield Slam for a hard-hitting impact that also heals you." },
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
      core = "Mortal Strike or Bloodthirst opens a Tempo: an 8 sec window, renewed by each one. In the Tempo, each " ..
          "of these abilities adds a Beat if it differs from the ability before it: Overpower, Slam, Whirlwind, " ..
          "Execute, Heroic Strike, Cleave, Rend, Hamstring, Victory Rush. Using the same one twice in a row loses a " ..
          "Beat instead. You hold up to 4 Beats, each raising your Physical damage by 5%; when the Tempo runs out, " ..
          "they are lost. The first Overpower in a Tempo adds 2 Beats; the first Whirlwind makes the Tempo 2 sec " ..
          "longer. At 4 Beats, your next Mortal Strike or Bloodthirst is a Crescendo: it deals 150% more damage, " ..
          "and a Crescendo Wave hits its target and up to 4 other enemies within 8 yards of it for 57% of your " ..
          "attack power per Beat as Physical damage (228% at 4). A new Tempo then opens. Execute at 4 Beats " ..
          "releases the Wave at half strength and keeps the Beats.",
      loop = "Mortal Strike opens the Tempo; vary your abilities for 4 Beats, then Mortal Strike for the Crescendo.",
      mods = {
        { name = "Quickened Tempo",
          text = "The Tempo lasts 10 sec instead of 8." },
        { name = "Forgiving Rhythm",
          text = "Using the same ability twice in a row adds a Beat instead of losing one." },
        { name = "Fifth Beat",
          text = "You hold up to 5 Beats, and the Crescendo needs all 5. It deals 190% more instead of 150%, and " ..
              "its Wave deals 285% of your attack power." },
        { name = "Rending Beat",
          text = "Rend adds 2 Beats instead of 1, and your Rend deals 20% more damage while a Tempo is open." },
        { name = "Sweeping Rhythm",
          text = "While Sweeping Strikes is on you, each Beat you gain also strikes another enemy within 8 yards of " ..
              "your target for 40% of your weapon damage." },
        { name = "Thundering Crescendo",
          text = "The Crescendo Wave hits up to 8 other enemies instead of 4, and deals 20% more to them." },
        { name = "Bloodied Crescendo",
          text = "The Crescendo also makes its target bleed for 60% of its damage over 6 sec." },
        { name = "Executioner's Crescendo",
          text = "After a Crescendo, your next Execute within 5 sec can be used at any health, costs no Rage and " ..
              "deals 80% more." },
        { name = "Bladestorm Finale",
          text = "Bladestorm at full Beats spends them: while it spins, each spin deals 25% more and sends out a " ..
              "Crescendo Wave at 40% strength." },
        { name = "Overpowering Crescendo",
          text = "A Crescendo lets you use Overpower for 5 sec, as if your target had dodged." },
        { name = "Battle Trance",
          text = "A Crescendo gives you 20 Rage." },
        { name = "Second Wind",
          text = "A Crescendo heals you for 3% of your maximum health." },
        { name = "Lingering Tempo",
          text = "The new Tempo after a Crescendo starts with 1 Beat, once every 15 sec." },
        { name = "Enraged Cadence",
          text = "While Death Wish is on you, each Beat gives 6% instead of 5%. Each Crescendo takes 15 sec off " ..
              "Death Wish's cooldown." },
        { name = "Victorious Cadence",
          text = "A Crescendo lets you use Victory Rush for 10 sec. Victory Rush adds a Beat like your other " ..
              "abilities." },
      },
      builds = {
        { name = "The Conductor", mods = { "Fifth Beat", "Bloodied Crescendo", "Battle Trance" },
          text = "Build to 5 Beats for a bigger Crescendo that leaves a bleed and gives Rage back." },
        { name = "The Whirlwind", mods = { "Sweeping Rhythm", "Thundering Crescendo", "Second Wind" },
          text = "For groups: every Beat and Crescendo Wave also hits the enemies around your target." },
        { name = "The Headsman", mods = { "Quickened Tempo", "Executioner's Crescendo", "Enraged Cadence" },
          text = "A longer Tempo, and each Crescendo makes your next Execute free at any health." },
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
      core = "Your Frost Fever and Blood Plague raise Festering Husks: every 3rd time they deal damage, a Husk " ..
          "rises beside that enemy (once every 4 sec at most), and Scourge Strike on an enemy with either disease " ..
          "raises one too. A Husk is a ghoul that stays 15 sec and attacks that enemy every 2 sec for 16% of your " ..
          "attack power as Shadow damage. Up to 3 at once; a 4th replaces the oldest. Death Coil bursts every Husk " ..
          "within 10 yards of its target: each deals 31% of your attack power as Shadow damage for every Husk " ..
          "bursting (93% each at 3) to its enemy, and a tenth of that to other enemies within 6 yards, giving them " ..
          "both diseases. Bursting 3 or more makes your rune closest to ready usable at once. Your ghoul's Claw on " ..
          "a Husk's enemy makes Husks attack 20% faster for 6 sec; a Husk in your Death and Decay bursts for 50% " ..
          "more; Pestilence bursts Husks within 10 yards of its target at 70%.",
      loop = "Keep your diseases up so Husks rise; Scourge Strike adds one. At 3 Husks, Death Coil bursts them all.",
      mods = {
        { name = "Swollen Husks",
          text = "Bursting Husks deal 40% more damage." },
        { name = "Shambling Horde",
          text = "You can have up to 5 Husks at once instead of 3. Blood Strike on an enemy with your Frost Fever " ..
              "or Blood Plague also raises one, once every 30 sec." },
        { name = "Enduring Husks",
          text = "Husks stay 20 sec instead of 15, and their attacks deal 15% more." },
        { name = "Gnawing Husks",
          text = "Husks deal 25% more to the enemy your ghoul is attacking, and each Husk raised takes 10 sec off " ..
              "Raise Dead's cooldown." },
        { name = "Bone Husks",
          text = "While Bone Shield is up, raising a Husk restores one of its charges (up to 3 every 20 sec), and " ..
              "your Husks deal 35% more." },
        { name = "Corpse Echo",
          text = "Each bursting Husk has a 20% chance to raise a new Husk beside its enemy." },
        { name = "Defiling Burst",
          text = "A Husk standing in your Death and Decay bursts for 250% more instead of 50%." },
        { name = "Plague Burst",
          text = "Pestilence bursts Husks at 130% strength instead of 70%." },
        { name = "Corpse Explosion",
          text = "Corpse Explosion, while one of your Husks is within 30 yards of you, bursts every Husk you have " ..
              "at 130% strength. No corpse needed." },
        { name = "Blighted Burst",
          text = "Enemies a burst hits also take 15% of that burst's damage again over 10 sec, as Shadow damage." },
        { name = "Virulence",
          text = "Bursts make your Frost Fever and Blood Plague last 2 sec longer on every enemy they hit." },
        { name = "Ebon Plague",
          text = "Enemies a burst hits take 15% more Shadow damage from you for 8 sec." },
        { name = "Death Pact",
          text = "Death Pact sacrifices one of your Husks instead of your ghoul when you have one, healing you for " ..
              "20% of your maximum health." },
        { name = "Gargoyle's Host",
          text = "Your Gargoyle's attacks raise a Husk beside their target, once every 8 sec." },
        { name = "Anti-Magic Feast",
          text = "Each Husk that bursts while Anti-Magic Shell is on you gives you a 10 sec shield absorbing 2% of " ..
              "your maximum health (they add up)." },
      },
      builds = {
        { name = "The Plaguebearer", mods = { "Swollen Husks", "Defiling Burst", "Ebon Plague" },
          text = "Gather 3 Husks, stand in Death and Decay, and Death Coil for huge bursts." },
        { name = "The Horde", mods = { "Shambling Horde", "Corpse Echo", "Virulence" },
          text = "Up to 5 Husks that raise more Husks and keep your diseases going." },
        { name = "The Necromancer", mods = { "Gnawing Husks", "Plague Burst", "Gargoyle's Host" },
          text = "Ghoul, Gargoyle and Husks fight together, and Pestilence bursts the Husks." },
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
      core = "Throw Glaive buries your glaive in its first target for 10 sec. That enemy is Anchored, and while the " ..
          "glaive is buried, Throw Glaive's button becomes Recall Glaive. Hitting the Anchored enemy adds Charges " ..
          "to the glaive, up to 5: Chaos Strike adds 1 (and deals 15% more for each Charge already there), Blade " ..
          "Dance adds 1 per dance, and Eye Beam adds 1 every 0.5 sec. Recall Glaive, or the 10 sec running out, " ..
          "pulls the glaive back to your hand: every enemy within 1.5 yards of the line between you and it takes " ..
          "120% of your attack power plus 15% for each Charge as Shadow damage, and the Anchored enemy takes 50% " ..
          "more. This can critically strike and is raised by your Shadow damage bonuses. Fel Rush through the " ..
          "Anchored enemy also recalls the glaive, at 60% strength, along your dash.",
      loop = "Throw Glaive to bury it, Chaos Strike that enemy to 5 Charges, then Recall Glaive through the line.",
      mods = {
        { name = "Deep Anchor",
          text = "The glaive stays buried 15 sec instead of 10 and holds up to 7 Charges." },
        { name = "Twin Glaives",
          text = "Throw Glaive also buries a second glaive in the enemy it bounces to (the same enemy if none). It " ..
              "shares the first glaive's Charges, and its recall deals 30% of the first's." },
        { name = "Searing Anchor",
          text = "The Anchored enemy takes 4% of your attack power as Shadow damage every second." },
        { name = "Demonic Anchor",
          text = "During Metamorphosis, Chaos Strike adds 2 Charges instead of 1." },
        { name = "Felblade Anchor",
          text = "Felblade on the Anchored enemy adds 3 Charges." },
        { name = "Wide Recall",
          text = "The recall hits enemies within 3 yards of its line instead of 1.5." },
        { name = "Rending Recall",
          text = "Enemies the recall hits also bleed for 20% of its damage over 6 sec." },
        { name = "Fel Rush Recall",
          text = "Fel Rush through the Anchored enemy recalls the glaive at full strength instead of 60%." },
        { name = "Nova Recall",
          text = "Chaos Nova within 8 yards of the Anchored enemy adds 3 Charges, then recalls the glaive, stunning " ..
              "every enemy it hits for 1 sec." },
        { name = "Eye of the Glaive",
          text = "Eye Beam adds a Charge every 0.2 sec instead of every 0.5 sec." },
        { name = "Hungering Glaive",
          text = "Catching the glaive gives you 5 Rage for each Charge it held." },
        { name = "Glaive Momentum",
          text = "Catching the glaive with 5 or more Charges takes 4 sec off Throw Glaive's cooldown." },
        { name = "Blurred Catch",
          text = "Catching the glaive with 5 or more Charges gives you Blur for 4 sec, and your Chaos Strikes deal " ..
              "25% more while it lasts." },
        { name = "Vengeful Catch",
          text = "Vengeful Retreat recalls the glaive at full strength as you leap away." },
        { name = "Barrage Glaive",
          text = "Fel Barrage within 8 yards of the Anchored enemy adds a Charge every 0.25 sec." },
      },
      builds = {
        { name = "The Harpooner", mods = { "Deep Anchor", "Rending Recall", "Hungering Glaive" },
          text = "Build up to 7 Charges for one huge recall that bleeds and refills your Rage." },
        { name = "The Ricochet", mods = { "Twin Glaives", "Wide Recall", "Glaive Momentum" },
          text = "Two glaives and wider recall lines, with Throw Glaive back sooner." },
        { name = "The Fel Dancer", mods = { "Demonic Anchor", "Fel Rush Recall", "Blurred Catch" },
          text = "In Metamorphosis, charge the glaive fast, Fel Rush through to recall it, and gain Blur." },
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
      core = "Rend marks its target as Condemned for 30 sec. Only one enemy can be Condemned at a time: Rend on " ..
          "another enemy moves the mark and clears its Wounds; Rend on the same enemy renews it. Hitting the " ..
          "Condemned carves Wounds into it, up to 5: Mortal Strike and Overpower carve 2, Slam and Whirlwind 1. " ..
          "Each Wound makes your Physical damage to that enemy 3% higher. At 5 Wounds (3 if it is below 20% " ..
          "health), Execute can be used on the Condemned at any health. That Execute is the Sentence: it hits as " ..
          "usual, and an axe falls with it for 70% of your attack power per Wound as Physical damage. The Wounds " ..
          "are spent. The axe is raised by your Physical damage bonuses.",
      loop = "Rend to Condemn, then Mortal Strike, Overpower, Slam or Whirlwind it to 5 Wounds; then Execute.",
      mods = {
        { name = "Deep Cuts",
          text = "Each Wound makes your Physical damage to the Condemned 5% higher instead of 3%." },
        { name = "Patient Blade",
          text = "The Condemned holds up to 7 Wounds, and the Sentence needs 7 (5 if it is below 20% health)." },
        { name = "Rending Cuts",
          text = "Your Rend on the Condemned deals 15% more for each Wound on it." },
        { name = "Measured Slam",
          text = "Slam on the Condemned carves 2 Wounds instead of 1." },
        { name = "Cruel Strikes",
          text = "Heroic Strike and Cleave on the Condemned carve a Wound and give you back 5 Rage." },
        { name = "Heavy Sentence",
          text = "The Sentence's axe deals 30% more." },
        { name = "Public Execution",
          text = "The axe deals 10% more, and also strikes up to 4 other enemies within 8 yards of the Condemned " ..
              "for 25% of its damage." },
        { name = "Bleeding Sentence",
          text = "The Sentence also makes the Condemned bleed for 15% of the axe's damage over 6 sec." },
        { name = "Sentence of Steel",
          text = "Each Bladestorm spin that hits the Condemned carves a Wound, and each Sentence takes 30 sec off " ..
              "Bladestorm's cooldown." },
        { name = "Final Sentence",
          text = "The axe deals 60% more to an enemy below 35% health." },
        { name = "Blood Price",
          text = "Each Sentence gives you 20 Rage." },
        { name = "Grim Resolve",
          text = "Each Sentence heals you for 4% of your maximum health." },
        { name = "Open Wounds",
          text = "After a Sentence, 1 Wound stays on the Condemned." },
        { name = "Berserker's Oath",
          text = "Berserker Rage carves 2 Wounds into the Condemned, wherever it is, and gives you 10 Rage." },
        { name = "Wrathful Oath",
          text = "While Death Wish is on you, Mortal Strike carves 3 Wounds instead of 2. Each Sentence takes 10 " ..
              "sec off Death Wish's cooldown." },
      },
      builds = {
        { name = "The Axeman", mods = { "Deep Cuts", "Heavy Sentence", "Blood Price" },
          text = "Carve 5 Wounds, drop a heavier axe, get Rage back, and repeat." },
        { name = "The Long Sentence", mods = { "Patient Blade", "Bleeding Sentence", "Open Wounds" },
          text = "Build to 7 Wounds for a bigger axe that bleeds and leaves a Wound behind." },
        { name = "The Gallows", mods = { "Rending Cuts", "Public Execution", "Wrathful Oath" },
          text = "Rend grows with each Wound, and the axe also hits the enemies around the Condemned." },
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
      core = "Crusader Strike, Divine Storm, Exorcism and Hammer of Wrath each give you 1 Zeal. You hold up to 5; " ..
          "Zeal lasts 20 sec, renewed each time you gain more. Judgement spends all your Zeal and calls the Verdict " ..
          "on its target: a hammer of Light dealing 40% of your power plus 45% of your power for each Zeal spent " ..
          "(265% at 5), as Holy damage. Your power is the higher of your Holy spell power and half your attack " ..
          "power. The Verdict can critically strike. While Avenging Wrath is on you, Crusader Strike gives 1 more " ..
          "Zeal. With Seal of Righteousness on you, the Verdict also strikes with your seal once for each Zeal " ..
          "spent. A Verdict that leaves its target below 20% health finishes Hammer of Wrath's cooldown.",
      loop = "Crusader Strike, Divine Storm, Exorcism and Hammer of Wrath build Zeal; Judgement spends it.",
      mods = {
        { name = "Fervent Strikes",
          text = "Crusader Strike gives 2 Zeal instead of 1." },
        { name = "Exorcist Zeal",
          text = "Exorcism gives 2 Zeal instead of 1, and casts 50% faster." },
        { name = "Righteous Cadence",
          text = "Every 4th hit of your Seal of Righteousness gives 1 Zeal (the Verdict's own seal strikes do not " ..
              "count)." },
        { name = "Storm of Zeal",
          text = "Divine Storm gives 1 Zeal for each enemy it hits, up to 3 (2 if it hits only one)." },
        { name = "Swift Judgement",
          text = "Judgement's cooldown is 8 sec instead of 10: more Verdicts, each with less Zeal." },
        { name = "Heavy Hammer",
          text = "The Verdict deals 25% more." },
        { name = "Echoing Verdict",
          text = "1.5 sec after the Verdict, a second hammer falls on the same enemy for 30% of its damage." },
        { name = "Consecrated Verdict",
          text = "The Verdict deals 30% more to an enemy standing in your Consecration, and also hits every other " ..
              "enemy in it for 20% of that damage." },
        { name = "Exorcist Verdict",
          text = "The Verdict finishes Exorcism's cooldown and makes your next Exorcism instant. Exorcism also " ..
              "calls a lesser Verdict at 50% strength for the Zeal you hold, without spending it." },
        { name = "Crusader Verdict",
          text = "The Verdict finishes Crusader Strike's cooldown, and your next Crusader Strike within 10 sec also " ..
              "deals 80% of your power as Holy damage." },
        { name = "Sentence",
          text = "The Verdict marks its target for 10 sec: your Holy damage to it is 15% higher, the Verdict itself " ..
              "included." },
        { name = "Final Judgement",
          text = "The Verdict deals 60% more to an enemy below 35% health." },
        { name = "Burning Sentence",
          text = "The Verdict's target also burns for 25% of the Verdict's damage over 6 sec." },
        { name = "Zealous Momentum",
          text = "A Verdict that spends 4 or more Zeal gives you 25% attack and casting speed for 6 sec." },
        { name = "Wrathful Verdict",
          text = "Each Zeal the Verdict spends takes 4 sec off Avenging Wrath's cooldown." },
      },
      builds = {
        { name = "The Executioner", mods = { "Fervent Strikes", "Heavy Hammer", "Final Judgement" },
          text = "Crusader Strike builds Zeal twice as fast for a heavier Verdict that finishes low-health enemies." },
        { name = "The Exorcist", mods = { "Exorcist Zeal", "Exorcist Verdict", "Sentence" },
          text = "Exorcism builds Zeal fast, and each Verdict readies an instant Exorcism." },
        { name = "The Consecrator", mods = { "Storm of Zeal", "Consecrated Verdict", "Burning Sentence" },
          text = "Fight in your Consecration so Divine Storm builds Zeal and the Verdict hits the whole group." },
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
          "Crane Kick, Whirling Dragon Punch) adds a Dragon Coil if it is not the same strike as the one before it. " ..
          "You hold up to 5 Coils; they last 15 sec, renewed each time you gain one. Each Coil makes your " ..
          "Windwalker strikes deal 2% more. A whole Fists of Fury channel counts as one strike. Rising Sun Kick " ..
          "with 5 Coils becomes Rising Dragon: it kicks as usual, spends the Coils, and a jade dragon bursts from " ..
          "its target for 75% of your attack power as Nature damage. The dragon can critically strike, and while " ..
          "Storm, Earth, and Fire is up, your spirits echo it like your other strikes.",
      loop = "Never repeat a strike back to back: each new one adds a Coil. At 5, Rising Sun Kick looses the " ..
          "dragon.",
      mods = {
        { name = "Tiger Flow",
          text = "Tiger Palm adds 2 Coils instead of 1." },
        { name = "Blackout Combo",
          text = "Blackout Kick right after Tiger Palm adds 2 Coils instead of 1." },
        { name = "Fists of the Dragon",
          text = "Each hit of Fists of Fury also adds a Coil (4 per channel), even when Fists of Fury repeats your " ..
              "last strike." },
        { name = "Crane Flow",
          text = "Spinning Crane Kick adds 1 more Coil for each combo point it spends beyond 2 (3 more at 5)." },
        { name = "Unbroken Flow",
          text = "Repeating a strike adds a Coil too, and each Coil gives 3% instead of 2%." },
        { name = "Greater Dragon",
          text = "The dragon deals 35% more." },
        { name = "Twin Dragons",
          text = "A second dragon strikes the same enemy 1 sec later for 35% of the first's damage." },
        { name = "Coiling Dragon",
          text = "The dragon wraps around its target, dealing 40% of its damage again over 6 sec." },
        { name = "Dragon's Breath",
          text = "The dragon also breathes on every enemy within 8 yards of its target, the target included, for " ..
              "25% of its damage." },
        { name = "Serpent's Wake",
          text = "Rising Dragon finishes Whirling Dragon Punch's cooldown, and your next Whirling Dragon Punch " ..
              "within 10 sec deals 50% more." },
        { name = "Storm Dragon",
          text = "Each Rising Dragon takes 10 sec off Storm, Earth, and Fire's cooldown." },
        { name = "Inner Peace",
          text = "Rising Dragon restores 40 Energy." },
        { name = "Blackout Strike",
          text = "Rising Dragon finishes Blackout Kick's cooldown, and your next 2 Blackout Kicks within 10 sec " ..
              "deal 100% more." },
        { name = "Dragon Combo",
          text = "Rising Dragon gives you 3 combo points." },
        { name = "Ancient Dragon",
          text = "The dragon deals 60% more to an enemy below 35% health." },
      },
      builds = {
        { name = "The Tiger", mods = { "Tiger Flow", "Greater Dragon", "Inner Peace" },
          text = "Tiger Palm builds Coils fast for a bigger dragon that refills your Energy." },
        { name = "The Fist", mods = { "Fists of the Dragon", "Twin Dragons", "Blackout Strike" },
          text = "Fists of Fury fills the Coils in one channel; two dragons and stronger Blackout Kicks follow." },
        { name = "The Storm", mods = { "Unbroken Flow", "Serpent's Wake", "Storm Dragon" },
          text = "Keep Storm, Earth, and Fire coming back and follow every dragon with Whirling Dragon Punch." },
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
      core = "While Holy Shield is on you, the Oath moves 10% of the damage each party member within 30 yards takes " ..
          "onto you. Damage you take fills your Burden, up to your maximum health: 25% of what your current target " ..
          "deals you, 3% of what other enemies deal you, and all of what you take for your party. Avenger's Shield " ..
          "releases it: 10% of the Burden as Holy damage to each enemy it hits, then an Aegis Ward (a 15 sec " ..
          "shield, added to any left) on you worth 150% of the Burden and on each party member within 30 yards " ..
          "worth 7.5%. Hammer of the Righteous and Shield of Righteousness take 3 sec off Avenger's Shield. The " ..
          "ally you cast Hand of Sacrifice on is Sworn: their next Aegis Ward is twice as large. Righteous Defense " ..
          "adds 3% of your maximum health to the Burden, plus 1% per enemy attacking its target (up to 3). During " ..
          "Divine Protection the Burden fills twice as fast.",
      loop = "Keep Holy Shield up and take the hits, then throw Avenger's Shield to turn the Burden into shields.",
      mods = {
        { name = "Heavy Oath",
          text = "The Oath moves 15% of your party's damage onto you instead of 10%, and that damage fills the " ..
              "Burden with 125% of its amount." },
        { name = "Martyr's Resolve",
          text = "The Burden gathers 33% of what your target deals you instead of 25%." },
        { name = "Shield of Grace",
          text = "Each attack you block while Holy Shield is up adds 0.5% of your maximum health to the Burden." },
        { name = "Consecrated Burden",
          text = "Each enemy your Consecration damages adds 0.25% of your maximum health to the Burden (1% per " ..
              "second at most)." },
        { name = "Judged Burden",
          text = "Your Judgements add 5% of your maximum health to the Burden." },
        { name = "Lasting Aegis",
          text = "Aegis Wards last 22 sec instead of 15 and absorb 5% more." },
        { name = "Bulwark of Faith",
          text = "Your own Aegis Ward is 7% larger; your party's are half as large." },
        { name = "Shared Aegis",
          text = "Your party's Aegis Wards are twice as large (15% of the Burden each)." },
        { name = "Righteous Echo",
          text = "Hammer of the Righteous adds 4.5% of your maximum health to every Aegis Ward of yours still " ..
              "holding." },
        { name = "Avenger's Return",
          text = "Avenger's Shield also hits 2 more enemies near its target, and its Burden damage is 60% higher." },
        { name = "Hand of the Sworn",
          text = "Hand of Sacrifice's cooldown is 1 min shorter, and the Burden fills 50% faster while it lasts." },
        { name = "Divine Guardian",
          text = "Divine Protection's cooldown is 1 min shorter. It gives each party member within 30 yards a 12 " ..
              "sec shield worth 15% of your maximum health, and the Burden fills three times as fast in it." },
        { name = "Righteous Intercession",
          text = "Righteous Defense adds 5% instead of 3%, and your target deals you 6% less damage for 6 sec." },
        { name = "Sanctified Oath",
          text = "Damage the Oath moves onto you is 35% lower; the Burden still gathers the full amount." },
        { name = "Unbroken Vow",
          text = "When your own Aegis Ward is used up, you are healed for 9% of your maximum health." },
      },
      builds = {
        { name = "The Shieldwall", mods = { "Martyr's Resolve", "Bulwark of Faith", "Righteous Intercession" },
          text = "Gather Burden from your target's hits and keep most of the shield for yourself." },
        { name = "The Bodyguard", mods = { "Heavy Oath", "Shared Aegis", "Divine Guardian" },
          text = "Take more of your party's damage and give them bigger shields in return." },
        { name = "The Avenger", mods = { "Consecrated Burden", "Avenger's Return", "Righteous Intercession" },
          text = "Consecrate a group and throw Avenger's Shield to hit more of them with the Burden." },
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
      core = "Immolate raises a Pyre on its target that lasts as long as your Immolate does. Only one Pyre burns at " ..
          "a time: Immolate on another enemy moves it there, Cinders and all. Each Incinerate or Shadow Bolt that " ..
          "hits the Pyre's enemy adds a Cinder (up to 5); Chaos Bolt adds 2 and Soul Fire 3. Every 2 sec the Pyre " ..
          "burns its enemy for 5% of your Fire spell power for each Cinder, as Fire damage. Conflagrate on the " ..
          "Pyre's enemy collapses the Pyre: 50% of your Fire spell power plus 40% for each Cinder (250% at 5) as " ..
          "Fire damage to it, and 30% of that to up to 4 other enemies within 8 yards. The Cinders are spent, and " ..
          "Conflagrate no longer uses up that Immolate. Shadowburn on the Pyre's enemy collapses it too, at 70% " ..
          "strength.",
      loop = "Immolate, three or four Incinerates, then Conflagrate; Chaos Bolt when it is ready.",
      mods = {
        { name = "Dry Tinder",
          text = "A critical Incinerate or Shadow Bolt on the Pyre's enemy adds 2 Cinders instead of 1." },
        { name = "Deep Pyre",
          text = "The Pyre holds up to 8 Cinders instead of 5." },
        { name = "Searing Kindling",
          text = "Searing Pain on the Pyre's enemy adds 2 Cinders." },
        { name = "Smoldering Brand",
          text = "Each time your Immolate deals its damage over time to the Pyre's enemy, it adds a Cinder." },
        { name = "Doom Kindling",
          text = "While your Curse of Doom is on the Pyre's enemy, the Pyre's burn deals twice as much." },
        { name = "Cataclysm",
          text = "The collapse deals 35% more to the Pyre's enemy." },
        { name = "Wildfire",
          text = "The collapse hits the other enemies for 60% of its damage instead of 30%." },
        { name = "Updraft",
          text = "After a collapse, your next 3 Incinerates or Shadow Bolts cast 30% faster." },
        { name = "Chaos Collapse",
          text = "Chaos Bolt on the Pyre's enemy collapses the Pyre at 60% strength without spending its Cinders, " ..
              "then adds 1 Cinder instead of 2." },
        { name = "Rekindle",
          text = "After a collapse, 2 of its Cinders stay in the Pyre." },
        { name = "Smoldering Ash",
          text = "Every enemy the collapse hits also burns for 45% of the damage it took over 6 sec." },
        { name = "Soul Ash",
          text = "Each Cinder a collapse spends takes 1.2 sec off the cast time of your next Soul Fire within 10 " ..
              "sec (6 sec at 5 Cinders)." },
        { name = "Rain of Ash",
          text = "A collapse rains ash where the Pyre's enemy stood for 6 sec: each second, up to 5 enemies within " ..
              "8 yards take 10% of your Fire spell power as Fire damage." },
        { name = "Kindled Soul",
          text = "Each Cinder a collapse spends raises your Fire damage by 5% for 10 sec (25% at most)." },
        { name = "Ashen Brand",
          text = "Conflagrate and your Immolate deal 40% more to the Pyre's enemy." },
      },
      builds = {
        { name = "The Furnace", mods = { "Deep Pyre", "Cataclysm", "Soul Ash" },
          text = "Build 8 Cinders for one huge collapse, then cast a fast Soul Fire." },
        { name = "The Wildfire", mods = { "Smoldering Brand", "Wildfire", "Rain of Ash" },
          text = "Immolate's burning adds Cinders, and every collapse spreads fire over the whole group." },
        { name = "The Chaos Pyre", mods = { "Doom Kindling", "Chaos Collapse", "Soul Ash" },
          text = "Curse of Doom doubles the Pyre's burn, and Chaos Bolt collapses it without spending its Cinders." },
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
      core = "Power Word: Shield also gives its target a Silver Ward: an extra shield absorbing 120% of your spell " ..
          "power for 15 sec. A new Ward adds to what is left of the old one, but one Ward never holds more than " ..
          "400% of your spell power. Each of your Power Word: Shields and Silver Wards that breaks gives you a " ..
          "Vigil (up to 10). When your Penance on an ally ends, it spends every Vigil in a Silver Nova: that ally " ..
          "and the 4 allies nearest it each gain a Silver Ward of 50% of your spell power for each Vigil. The " ..
          "Nova's Wards give no Vigils. Flash Heal or Binding Heal on an ally with Weakened Soul gives a Ward of " ..
          "50%. Pain Suppression fills your Vigils to 10 and gives a Ward of 300%. Renew on an ally with a Silver " ..
          "Ward makes it last 15 sec longer.",
      loop = "Shield anyone without Weakened Soul, keep Renew and Prayer of Mending going, and Penance the tank.",
      mods = {
        { name = "Tempered Ward",
          text = "Every Silver Ward you give absorbs 40% more (still 400% of your spell power at most)." },
        { name = "Hallowed Ward",
          text = "A Silver Ward that breaks heals its ally for 30% of what it held." },
        { name = "Renewed Ward",
          text = "Renew also gives its target a Silver Ward of 100% of your spell power." },
        { name = "Binding Ward",
          text = "Binding Heal gives a Silver Ward of 25% of your spell power to its target and to you." },
        { name = "Mending Ward",
          text = "Each heal of your Prayer of Mending gives that ally a Silver Ward of 40% of your spell power." },
        { name = "Steadfast Vigil",
          text = "Your Power Word: Shields and Silver Wards also give a Vigil once they have absorbed half their " ..
              "amount (not the Nova's Wards)." },
        { name = "Deep Vigil",
          text = "The Silver Nova's Wards are 4% stronger for each Vigil it spends (40% at 10)." },
        { name = "Echoing Vigil",
          text = "The Silver Nova's Wards give half a Vigil each when they break." },
        { name = "Mending Vigil",
          text = "The first 3 heals of each Prayer of Mending give you a Vigil each." },
        { name = "Suppressing Vigil",
          text = "Pain Suppression's cooldown is 2 min 15 sec shorter (45 sec instead of 3 min)." },
        { name = "Radiant Penance",
          text = "The Silver Nova's Wards are 30% stronger." },
        { name = "Swift Penance",
          text = "Penance's cooldown is 4 sec shorter (8 sec instead of 12)." },
        { name = "Mending Penance",
          text = "The Silver Nova also heals each ally it shields for 25% of the Ward it gives." },
        { name = "Greater Aegis",
          text = "Greater Heal also spends all your Vigils: its target gains a Silver Ward of 260% of your spell " ..
              "power for each Vigil (400% at most)." },
        { name = "Prayer of Shielding",
          text = "Prayer of Healing also spends all your Vigils in a Silver Nova 30% stronger, on every ally it " ..
              "heals." },
      },
      builds = {
        { name = "The Bulwark", mods = { "Tempered Ward", "Steadfast Vigil", "Radiant Penance" },
          text = "Thicker Wards, Vigils from half-broken shields, and a stronger Nova from Penance." },
        { name = "The Mending Choir", mods = { "Mending Ward", "Mending Vigil", "Mending Penance" },
          text = "Prayer of Mending gives Wards and Vigils, and the Nova heals as it shields." },
        { name = "The Tank's Wall", mods = { "Hallowed Ward", "Steadfast Vigil", "Greater Aegis" },
          text = "Save your Vigils and spend them on one ally with Greater Heal." },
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
      core = "Each Shear that hits shatters a Soul Fragment from its target. Immolation Aura shatters one from each " ..
          "enemy it burns with its first burn (as you cast it) and with its last. Fragments circle you, up to 10; " ..
          "each fades 30 sec after it was shattered, and past 10 the oldest is lost. Soul Cleave consumes every " ..
          "fragment you hold, each healing you for 6% of your maximum health. Demon Spikes consumes up to 3 the " ..
          "same way, oldest first. Spirit Bomb consumes them all for damage instead: each deals 8% of your attack " ..
          "power as Fire damage to every enemy within 8 yards of you and heals you for 3%. Soul Barrier consumes " ..
          "them all into an absorb shield of 6% of your maximum health each.",
      loop = "Shear and Immolation Aura to gather fragments; Soul Cleave or Demon Spikes to heal when you take " ..
          "damage.",
      mods = {
        { name = "Rending Shear",
          text = "Each Shear has a 35% chance to shatter a second fragment." },
        { name = "Searing Harvest",
          text = "Immolation Aura's middle burn shatters fragments too: 2 from your current target and 1 from each " ..
              "other enemy it burns." },
        { name = "Chained Souls",
          text = "Sigil of Chains' cooldown is 30 sec shorter. As it pulls, your current target shatters 3 " ..
              "fragments and each other enemy it pulls shatters 1." },
        { name = "Branded Harvest",
          text = "Fiery Brand's cooldown is 30 sec shorter. Each time you hit the branded enemy, it shatters a " ..
              "fragment, at most once every 1 sec." },
        { name = "Glaive Harvest",
          text = "Each enemy Throw Glaive hits shatters a fragment." },
        { name = "Deep Reliquary",
          text = "Up to 15 fragments circle you instead of 10." },
        { name = "Ripened Souls",
          text = "A fragment that has circled you for 4 sec or more heals 30% more when consumed." },
        { name = "Soul Ward",
          text = "While 4 or more fragments circle you, you take 5% less damage." },
        { name = "Demonic Reliquary",
          text = "During Fel Metamorphosis, fragments heal 35% more and each Shear shatters one more." },
        { name = "Blurred Reliquary",
          text = "Blur also consumes every fragment into an absorb shield of 9% of your maximum health each, " ..
              "lasting 10 sec." },
        { name = "Gorge",
          text = "Fragments consumed by Soul Cleave heal 20% more." },
        { name = "Lingering Feast",
          text = "Each fragment Soul Cleave consumes also heals you for 1.8% of your maximum health over 6 sec." },
        { name = "Volatile Souls",
          text = "Spirit Bomb's fragments deal 14% of your attack power each instead of 8%, and heal you for 110% " ..
              "of a fragment's normal heal instead of half." },
        { name = "Bulwark of Souls",
          text = "Soul Barrier's cooldown is 10 sec shorter, and each fragment adds 7.5% of your maximum health to " ..
              "its shield instead of 6%." },
        { name = "Spiked Feast",
          text = "Demon Spikes consumes up to 5 fragments instead of 3, and they heal 20% more." },
      },
      builds = {
        { name = "The Hoarder", mods = { "Searing Harvest", "Deep Reliquary", "Volatile Souls" },
          text = "Burn packs with Immolation Aura, hold up to 15 fragments, then spend them all on a stronger " ..
              "Spirit Bomb." },
        { name = "The Glutton", mods = { "Rending Shear", "Ripened Souls", "Gorge" },
          text = "Gather extra fragments with Shear, let them ripen, and eat them with Soul Cleave for big heals." },
        { name = "The Spiked Wall", mods = { "Branded Harvest", "Soul Ward", "Spiked Feast" },
          text = "Brand your target for a steady flow of fragments, take less damage while you hold 4, and heal " ..
              "through Demon Spikes." },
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
      core = "Each tick of your Shadow Word: Pain (each time it deals its damage over time) adds a Whisper to that " ..
          "enemy: a mark of yours, up to 5 on an enemy, fading 20 sec after the last one was added. Each tick of " ..
          "Mind Sear adds a Whisper to every enemy it hits and puts your Shadow Word: Pain on those without it; " ..
          "each tick of Mind Flay adds one to its target. Mind Blast unleashes a Psychic Tide at its target: every " ..
          "enemy within 10 yards of it that carries your Whispers takes 16% of your Shadow spell power as Shadow " ..
          "damage for each Whisper, and Mind Blast's target takes 60% more. The Tide spends those Whispers. Shadow " ..
          "Word: Death unleashes the Tide too.",
      loop = "Shadow Word: Pain on your target, Mind Sear into packs, then Mind Blast and Shadow Word: Death on " ..
          "cooldown.",
      mods = {
        { name = "Restless Whispers",
          text = "Up to 8 Whispers gather on an enemy instead of 5." },
        { name = "Vampiric Whispers",
          text = "Each tick of your Vampiric Touch adds a Whisper to its target and to every enemy within 10 yards " ..
              "of it." },
        { name = "Plague Whispers",
          text = "Each tick of your Devouring Plague adds 2 Whispers to its target and deals 25% more damage." },
        { name = "Echoing Whispers",
          text = "The Tide leaves up to 2 Whispers on each enemy it hits instead of spending them all." },
        { name = "Searing Whispers",
          text = "Each Mind Sear tick also hits the enemy you channel it on for half that tick's damage, and adds a " ..
              "Whisper to it." },
        { name = "Crashing Tide",
          text = "The Tide deals 30% more damage." },
        { name = "Undertow",
          text = "Enemies the Tide hits take 10% more Shadow damage from you for 8 sec." },
        { name = "Deathly Tide",
          text = "A Tide from Shadow Word: Death counts every Whisper twice." },
        { name = "Rising Tide",
          text = "Each enemy the Tide hits takes 0.5 sec off Mind Blast's cooldown, up to 2.5 sec per Tide." },
        { name = "Tide of Pain",
          text = "The Tide deals 15% more damage and puts a fresh Shadow Word: Pain on every enemy it hits." },
        { name = "Lingering Madness",
          text = "Every enemy the Tide hits takes 40% of that damage again as Shadow damage over 6 sec." },
        { name = "Shadowy Apparitions",
          text = "Each enemy the Tide hits that had 3 or more Whispers sends a Shadowy Apparition at another enemy " ..
              "within 20 yards: 30% of your Shadow spell power as Shadow damage." },
        { name = "Devouring Madness",
          text = "Each enemy the Tide hits without your Devouring Plague catches Devouring Madness: your Devouring " ..
              "Plague's full damage over the same time. The Tide deals 20% more to enemies with either." },
        { name = "Searing Madness",
          text = "For 5 sec after a Tide, your Mind Sear deals 35% more damage." },
        { name = "Echoing Tide",
          text = "2 sec after a Tide, it hits each enemy it hit again for 35% of the damage it dealt them." },
      },
      builds = {
        { name = "The Choir", mods = { "Restless Whispers", "Tide of Pain", "Devouring Madness" },
          text = "Stack up to 8 Whispers on every enemy, and let each Tide spread your Shadow Word: Pain and " ..
              "Devouring Plague." },
        { name = "The Undertow", mods = { "Searing Whispers", "Undertow", "Searing Madness" },
          text = "Channel Mind Sear on packs; each Tide makes your Shadow damage and the next 5 sec of Mind Sear " ..
              "hit harder." },
        { name = "The Echoing Mind", mods = { "Echoing Whispers", "Crashing Tide", "Echoing Tide" },
          text = "Every Tide hits harder, strikes again 2 sec later, and leaves Whispers behind for the next one." },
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
      core = "You take the form of a seraph while this rune is bound, and your healing is 15% more effective. Each " ..
          "critical heal you land gives you a Radiance, a charge of holy light (up to 5). It also has a 50% chance " ..
          "to heal up to 3 other party members within 15 yards of its target for 30% of the critical heal (Wings of " ..
          "the Light), and heals the most injured party member within 40 yards for 90% of it (Guardian's Blessing). " ..
          "Every 5 sec you and each party member within 40 yards are healed for 6% of maximum health (Divine " ..
          "Presence). Seraphic Flare, which replaces Guardian Spirit, spends all your Radiance: its target and the " ..
          "4 party members nearest it (within 30 yards) are each healed for 90% of your spell power per Radiance. " ..
          "Once every 5 min, a party member within 40 yards (not you) who would die is healed for 150% of their " ..
          "maximum health instead (Guardian Seraph). Tree of Life's button changes your look.",
      loop = "Heal as usual: your critical heals build Radiance; press Seraphic Flare at 5 Radiance to heal the " ..
          "group.",
      mods = {
        { name = "Searing Halo",
          text = "Your heals have 5% more critical strike chance." },
        { name = "Circle of Radiance",
          text = "Circle of Healing heals 20% more, and each of its critical heals gives 2 Radiance instead of 1." },
        { name = "Verdant Radiance",
          text = "Your Rejuvenation's ticks (its heals over time) can be critical, bringing Wings of the Light and " ..
              "Guardian's Blessing; each critical tick gives half a Radiance." },
        { name = "Mending Feathers",
          text = "Every heal of your Prayer of Mending gives a Radiance, critical or not: its first heal and each " ..
              "heal after it jumps." },
        { name = "Swift Ascent",
          text = "Swiftmend is always a critical heal, and gives 2 Radiance instead of 1." },
        { name = "Wide Wings",
          text = "Wings of the Light comes with every critical heal instead of half of them, and reaches up to 4 " ..
              "allies instead of 3." },
        { name = "Ancestral Seraph",
          text = "Guardian's Blessing heals for 10% more of the critical heal for each rank of Ancestral Awakening " ..
              "you know (120% instead of 90% at rank 3)." },
        { name = "Renewing Blessing",
          text = "Guardian's Blessing has a 40% chance to put your Renew on its ally if they don't have it." },
        { name = "Verdant Wings",
          text = "Wings of the Light heals allies who have your Rejuvenation for 105% of the critical heal instead " ..
              "of 30%." },
        { name = "Radiant Presence",
          text = "Divine Presence heals every 3 sec instead of 5, and its heals can be critical (50% more); every " ..
              "two critical heals give a Radiance." },
        { name = "Blinding Flare",
          text = "Seraphic Flare heals 40% more." },
        { name = "Ascension",
          text = "Seraphic Flare's chance to be a critical heal is your Holy critical chance plus 50%." },
        { name = "Guardian Flare",
          text = "Seraphic Flare's target receives 40% more of your healing for 10 sec, and each Flare takes 10 sec " ..
              "off Guardian Seraph's 5 min wait." },
        { name = "Rejuvenating Flare",
          text = "Seraphic Flare puts a 9 sec Rejuvenation on each ally it heals who doesn't have yours." },
        { name = "Prayer of Light",
          text = "Prayer of Healing also spends your Radiance as a Seraphic Flare on its first target, 25% " ..
              "stronger." },
      },
      builds = {
        { name = "The Seraph", mods = { "Searing Halo", "Wide Wings", "Ascension" },
          text = "More critical heals, Wings of the Light on every one, and a Seraphic Flare that is often " ..
              "critical." },
        { name = "The Grove Angel", mods = { "Verdant Radiance", "Verdant Wings", "Rejuvenating Flare" },
          text = "Rejuvenation's critical ticks build Radiance, the Wings favor allies with Rejuvenation, and the " ..
              "Flare spreads more of it." },
        { name = "The Ancestral Guardian", mods = { "Mending Feathers", "Ancestral Seraph", "Guardian Flare" },
          text = "Prayer of Mending builds Radiance, Guardian's Blessing heals more, and each Flare brings Guardian " ..
              "Seraph back sooner." },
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
      core = "Your three area attacks each call a spirit to your side: Fists of Fury the Fire spirit, Spinning " ..
          "Crane Kick the Storm spirit, Whirling Dragon Punch the Earth spirit. A spirit stays 15 sec; calling it " ..
          "again renews it. Each time one of those three attacks hits an enemy, every spirit at your side strikes " ..
          "that enemy again for 11% of the damage dealt (an echo): the Fire spirit as Fire damage, the Storm and " ..
          "Earth spirits as Nature damage. When a call brings the third spirit (it was away while the other two " ..
          "were at your side), the Triad bursts: 30% of your attack power as Nature damage to every enemy within 8 " ..
          "yards of you; it can critically strike. While Storm, Earth, and Fire is active, its Earth and Fire " ..
          "spirits count as yours.",
      loop = "Use Fists of Fury, Spinning Crane Kick and Whirling Dragon Punch in turn; the third spirit sets off " ..
          "the Triad.",
      mods = {
        { name = "Lasting Spirits",
          text = "Your spirits stay 20 sec instead of 15." },
        { name = "Rising Earth",
          text = "Rising Sun Kick also calls the Earth spirit." },
        { name = "Kindled Palm",
          text = "Tiger Palm also calls the Fire spirit." },
        { name = "Spirits Embodied",
          text = "Storm, Earth, and Fire calls all three spirits at once and sets off a Triad." },
        { name = "Crane's Call",
          text = "Spinning Crane Kick at 5 combo points also calls one spirit that is away: the Fire spirit first, " ..
              "else the Earth spirit." },
        { name = "Fierce Spirits",
          text = "Your spirits' echoes deal 30% more." },
        { name = "Burning Spirit",
          text = "Each Fire spirit echo also burns its enemy for 50% of the echo's damage over 6 sec." },
        { name = "Spirit Fists",
          text = "Your spirits also echo Tiger Palm, Blackout Kick and Rising Sun Kick, for half as much (5.5% of " ..
              "the damage)." },
        { name = "Raging Storm",
          text = "The Storm spirit's echoes deal twice as much." },
        { name = "Earthen Resonance",
          text = "Fists of Fury, Spinning Crane Kick and Whirling Dragon Punch deal 4% more for each spirit at your " ..
              "side (12% with all three)." },
        { name = "Greater Triad",
          text = "The Triad deals 60% more." },
        { name = "Triad Harmony",
          text = "For 8 sec after a Triad, your spirits' echoes deal 50% more." },
        { name = "Triad Flow",
          text = "Each Triad takes 10 sec off Fists of Fury's cooldown." },
        { name = "Crane Triad",
          text = "Each Triad gives you 5 combo points." },
        { name = "Triad Echo",
          text = "3 sec after a Triad, it bursts again for half its damage." },
      },
      builds = {
        { name = "The Gathering", mods = { "Spirits Embodied", "Fierce Spirits", "Greater Triad" },
          text = "Storm, Earth, and Fire calls every spirit at once, with stronger echoes and a stronger Triad." },
        { name = "The Crane", mods = { "Crane's Call", "Raging Storm", "Crane Triad" },
          text = "Spinning Crane Kick at 5 combo points calls two spirits, and each Triad refills your combo points " ..
              "for the next one." },
        { name = "The Open Hand", mods = { "Rising Earth", "Spirit Fists", "Triad Harmony" },
          text = "Your single-target kicks and palms are echoed too, and each Triad makes every echo stronger for 8 " ..
              "sec." },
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
      core = "Each melee swing that lands puts a Void Edge on your blade for 10 sec (one at a time). Your next " ..
          "shadow spell uses it: the spell is instant, strikes through your weapon for 50% of a weapon swing as " ..
          "Shadow damage, and adds a Weave (up to 5, lasting 20 sec). Shadow spells: Mind Blast, Shadow Word: Pain, " ..
          "Devouring Plague, Vampiric Touch, Shadow Word: Death, Void Lash, Shadow Bolt, Corruption, Curse of " ..
          "Agony, Mortal Coil, Shadowburn, Haunt, Unstable Affliction, Seed of Corruption and the Death Knight's " ..
          "Death Coil. Each one you cast charges your next 2 swings for 15 sec: each deals an extra 30% of your " ..
          "Shadow spell power as Shadow damage. At 5 Weaves, Mind Blast, Shadow Bolt, Mortal Coil, Death Coil, " ..
          "Shadowburn or Haunt becomes Void Rend: it spends the Weaves to deal 66% of your Shadow spell power per " ..
          "Weave as Shadow damage to its target (it can critically strike) and 15% of that to every other enemy " ..
          "within 8 yards, putting your Shadow Word: Pain and Corruption on them. Mind Flay becomes Void Lash: " ..
          "instant, melee range, 3 sec cooldown, its whole channel in one blow.",
      loop = "Swing, cast, swing, cast: swings ready instant spells, spells charge swings; at 5 Weaves, cast Void " ..
          "Rend.",
      mods = {
        { name = "Keen Edge",
          text = "A Void Edge's strike through your weapon deals 100% of a weapon swing instead of 50%." },
        { name = "Twin Edge",
          text = "Your blade holds up to 2 Void Edges, and a critical swing puts on 2 at once." },
        { name = "Deep Charge",
          text = "Your charged swings deal 50% more." },
        { name = "Vampiric Edge",
          text = "Every third tick of your Vampiric Touch (its damage over time) puts a Void Edge on your blade." },
        { name = "Devouring Edge",
          text = "Every second tick of your Devouring Plague on the enemy you are attacking in melee adds a Weave." },
        { name = "Greater Rend",
          text = "Void Rend deals 30% more." },
        { name = "Lingering Void",
          text = "Void Rend's target takes 40% of its damage again as Shadow damage over 6 sec." },
        { name = "Void Cleave",
          text = "Void Rend hits the other enemies within 8 yards for 45% of its damage instead of 15%." },
        { name = "Death's Rend",
          text = "Shadow Word: Death cast with a Void Edge adds 3 Weaves instead of 1." },
        { name = "Collapsing Void",
          text = "Void Rend deals 60% more to an enemy below 35% health." },
        { name = "Unending Pain",
          text = "Void Rend renews your Shadow Word: Pain and Corruption on its target and every enemy it hits, and " ..
              "your Shadow Word: Pain deals 20% more." },
        { name = "Plague Spread",
          text = "If Void Rend's target has your Devouring Plague, Void Rend spreads it to the other enemies it " ..
              "hits." },
        { name = "Unbroken Weave",
          text = "Void Rend leaves you 1 Weave instead of none." },
        { name = "Void Shroud",
          text = "Void Rend shields you for 15% of the damage it deals to its target, for 10 sec." },
        { name = "Tormented Wound",
          text = "For 8 sec after a Void Rend, your Shadow Word: Pain deals 60% more to its target." },
      },
      builds = {
        { name = "The Weaver", mods = { "Twin Edge", "Greater Rend", "Unbroken Weave" },
          text = "Two Void Edges at once, a stronger Void Rend, and 1 Weave kept after each Rend." },
        { name = "The Plaguebearer", mods = { "Devouring Edge", "Void Cleave", "Plague Spread" },
          text = "Devouring Plague builds Weaves, and Void Rend spreads it and hits the whole pack harder." },
        { name = "The Torturer", mods = { "Keen Edge", "Lingering Void", "Tormented Wound" },
          text = "Harder Void Edge strikes, and every Void Rend leaves its target bleeding shadow and your Shadow " ..
              "Word: Pain stronger on it." },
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
      core = "Each enemy your Chain Lightning or Lightning Bolt hits while it burns with your Flame Shock adds a " ..
          "Magma to your Heart (up to 10; they fade 30 sec after the last one was added). Lava Burst on an enemy " ..
          "burning with your Flame Shock spends all your Magma in an eruption: 40% of your Fire spell power plus " ..
          "18% per Magma as Fire damage to its target and up to 7 other enemies within 8 yards, which also catch " ..
          "your Flame Shock. The eruption leaves a Lava Pool there for 8 sec: every second it deals 5% of your Fire " ..
          "spell power as Fire damage to up to 8 enemies within 8 yards of it and puts your Flame Shock on those " ..
          "without it. Elemental Mastery fills the Heart to 10.",
      loop = "Flame Shock, then Chain Lightning or Lightning Bolt to fill the Heart, then Lava Burst to erupt it.",
      mods = {
        { name = "Overcharge",
          text = "A critical Chain Lightning or Lightning Bolt hit on a Flame Shocked enemy adds 3 Magma instead of " ..
              "1." },
        { name = "Smoldering Core",
          text = "Your Flame Shock adds a Magma each time it deals its damage over time, at most once a second." },
        { name = "Earthen Core",
          text = "Earth Shock on an enemy burning with your Flame Shock adds 3 Magma." },
        { name = "Thunderous Heart",
          text = "Thunderstorm fills the Heart to 10 Magma." },
        { name = "Fulgurite",
          text = "Lightning Bolt on a Flame Shocked enemy adds 2 Magma instead of 1." },
        { name = "Violent Eruption",
          text = "The eruption deals 30% more." },
        { name = "Molten Core",
          text = "The eruption deals 60% more to Lava Burst's target." },
        { name = "Surging Magma",
          text = "After an eruption, your next 2 Chain Lightnings or Lightning Bolts within 15 sec are instant." },
        { name = "Aftershock",
          text = "2 sec after an eruption, the ground erupts again for 35% of its damage." },
        { name = "Flowing Lava",
          text = "Lava Burst's cooldown is 3 sec shorter." },
        { name = "Searing Pool",
          text = "Your Lava Pool deals twice as much damage." },
        { name = "Obsidian Pool",
          text = "Enemies in your Lava Pool take 10% more Fire damage from you." },
        { name = "Shocking Pool",
          text = "Your Flame Shock deals 60% more to enemies in your Lava Pool." },
        { name = "Conductive Pool",
          text = "While your Lava Pool lasts, Chain Lightning jumps to 2 more enemies." },
        { name = "Heartfire Pool",
          text = "Every 2 sec, if your Lava Pool burned 2 or more enemies that second, it adds a Magma." },
      },
      builds = {
        { name = "The Caldera", mods = { "Smoldering Core", "Aftershock", "Heartfire Pool" },
          text = "Flame Shock and the Lava Pool keep adding Magma, and every eruption strikes twice." },
        { name = "The Forge", mods = { "Earthen Core", "Molten Core", "Searing Pool" },
          text = "Earth Shock fills the Heart fast, the eruption hits Lava Burst's target hardest, and the pool " ..
              "burns twice as hard." },
        { name = "The Storm Heart", mods = { "Thunderous Heart", "Surging Magma", "Conductive Pool" },
          text = "Thunderstorm fills the Heart, eruptions make your lightning instant, and Chain Lightning reaches " ..
              "more enemies near the pool." },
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
      core = "Each Shadow Bolt or Incinerate that hits calls a Wild Imp beside its target for 15 sec (up to 6 at " ..
          "once; a new one sends the oldest home). Every 2 sec each imp hurls a Fel Firebolt at your current target " ..
          "(within 40 yards; otherwise at the enemy it was called to) for 11% of your Fire spell power as Fire " ..
          "damage. Soul Fire's cast is 1 sec faster for each imp out (5 sec at most). When Soul Fire lands, every " ..
          "imp implodes on its target: each deals 55% of your Fire spell power as Fire damage to it and 35% of that " ..
          "to up to 4 other enemies within 8 yards, and the imps are gone. Chaos Bolt calls 2 imps; during " ..
          "Metamorphosis, Shadow Bolt and Incinerate call 2.",
      loop = "Corruption and Immolate up, Shadow Bolt four or five times, then a quick Soul Fire to implode the " ..
          "imps.",
      mods = {
        { name = "Twin Summons",
          text = "A critical Shadow Bolt or Incinerate calls 1 more imp." },
        { name = "Searing Summons",
          text = "Searing Pain calls an imp, at most once every 6 sec." },
        { name = "Legion's Reach",
          text = "Your imps stay 20 sec instead of 15, and up to 8 can be out instead of 6." },
        { name = "Felguard Vanguard",
          text = "Every 4th imp you call brings a Felguard for 12 sec: every 2 sec it strikes its enemy and the 2 " ..
              "nearest enemies within 5 yards for 22% of your Fire spell power." },
        { name = "Infernal Brand",
          text = "Immolate calls 2 imps." },
        { name = "Violent Implosion",
          text = "Each imp's implosion deals 35% more." },
        { name = "Wide Implosion",
          text = "The implosion hits the other enemies for 80% of its damage instead of 35%." },
        { name = "Soul Harvest",
          text = "Soul Fire deals 12% more for each imp it implodes." },
        { name = "Rising Legion",
          text = "After the imps implode, Soul Fire calls 1 fresh imp." },
        { name = "Felguard's Arrival",
          text = "A Soul Fire that implodes 5 or more imps calls a Felguard for 10 sec: every 2 sec it strikes its " ..
              "enemy and the 2 nearest enemies within 5 yards for 22% of your Fire spell power." },
        { name = "Demonic Pact",
          text = "Each imp out raises your Fire and Shadow damage by 2%." },
        { name = "Burning Legion",
          text = "Each Fel Firebolt also burns its enemy for 40% of its damage over 6 sec." },
        { name = "Corrupted Legion",
          text = "Fel Firebolts deal 25% more to an enemy with your Corruption." },
        { name = "Frenzied Imps",
          text = "Your imps hurl a Fel Firebolt every 1.5 sec instead of 2." },
        { name = "Empowered Legion",
          text = "Demonic Empowerment calls 3 imps at your target, and for 6 sec your imps and Felguards attack " ..
              "twice as fast." },
      },
      builds = {
        { name = "The Warband", mods = { "Felguard Vanguard", "Felguard's Arrival", "Empowered Legion" },
          text = "Felguards fight beside your imps all fight long: from every 4th imp, from big implosions, and " ..
              "from Demonic Empowerment." },
        { name = "The Brand", mods = { "Infernal Brand", "Violent Implosion", "Demonic Pact" },
          text = "Immolate calls extra imps, each implosion hits harder, and every imp out raises your damage." },
        { name = "The Swarm", mods = { "Felguard Vanguard", "Wide Implosion", "Demonic Pact" },
          text = "For packs: Felguards cleave, every imp out raises your damage, and the implosion hits nearby " ..
              "enemies almost as hard." },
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
      core = "Holy Fire lights the Penitent Flame on its target for 12 sec. Only one enemy can be Penitent: Holy " ..
          "Fire on another enemy moves the Flame there, and its Fervor is lost. Each Smite that hits the Penitent " ..
          "enemy adds a Fervor (up to 5) and renews the Flame to 12 sec; each Penance bolt that hits it adds a " ..
          "Fervor too. Every second the Flame deals 4% of your Holy spell power, plus 4% per Fervor, as Holy " ..
          "damage. Holy Fire on the Penitent enemy absolves it before lighting a fresh Flame: 50% of your Holy " ..
          "spell power plus 40% per Fervor as Holy damage to it, and 25% of that to up to 4 other enemies within 8 " ..
          "yards. The Fervor is spent.",
      loop = "Holy Fire, then Smite four or five times on the same enemy, then Holy Fire again.",
      mods = {
        { name = "Zealous Fire",
          text = "A critical Smite on the Penitent enemy adds 2 Fervor instead of 1." },
        { name = "Deep Penitence",
          text = "The Flame holds up to 8 Fervor instead of 5." },
        { name = "Mind's Fervor",
          text = "Mind Blast on the Penitent enemy adds 2 Fervor." },
        { name = "Painful Penitence",
          text = "Each time your Shadow Word: Pain deals damage to the Penitent enemy, it adds a Fervor." },
        { name = "Sacred Kindling",
          text = "Holy Fire's own burn on the Penitent enemy adds a Fervor, at most once every 2 sec." },
        { name = "Wrath of the Light",
          text = "The absolution deals 35% more to the Penitent enemy." },
        { name = "Spreading Penance",
          text = "The absolution hits the other enemies for 60% of its damage instead of 25%." },
        { name = "Lingering Zeal",
          text = "After an absolution, the new Flame keeps up to 2 of the spent Fervor." },
        { name = "Kindled Censer",
          text = "Holy Fire's cooldown is 4 sec shorter." },
        { name = "Lashing Penance",
          text = "When Penance's channel on the Penitent enemy runs its full length, it absolves the enemy at half " ..
              "strength without spending the Fervor." },
        { name = "Searing Brand",
          text = "The Flame's burn deals 50% more." },
        { name = "Smoldering Penance",
          text = "Every enemy the absolution hits also burns for 35% of that damage over 6 sec." },
        { name = "Sacred Fire",
          text = "Smite and Holy Fire deal 20% more to the Penitent enemy." },
        { name = "Surging Flame",
          text = "A critical Smite on the Penitent enemy makes your next Smite within 10 sec instant." },
        { name = "Martyr's Mark",
          text = "An absolution marks its target: it takes 10% more Holy damage from you for 10 sec." },
      },
      builds = {
        { name = "The Zealot", mods = { "Zealous Fire", "Wrath of the Light", "Searing Brand" },
          text = "Critical Smites build Fervor fast, for a harder absolution and a hotter Flame on one enemy." },
        { name = "The Censer", mods = { "Sacred Kindling", "Spreading Penance", "Smoldering Penance" },
          text = "Holy Fire's burn adds Fervor, and every absolution hits and burns the whole pack." },
        { name = "The Penitent", mods = { "Painful Penitence", "Lashing Penance", "Martyr's Mark" },
          text = "For priests with Penance and Shadow Word: Pain: more Fervor, an extra absolution from each full " ..
              "Penance, and a mark for more Holy damage." },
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
      core = "Each tick of your Corruption or Unstable Affliction (each time it deals its damage over time), on any " ..
          "enemy, harvests a Soul Fragment: a wisp flies from the enemy to you. You hold up to 10; they fade if you " ..
          "gain or spend none for 30 sec. Each tick of your Drain Soul reaps up to 4 of them in a Soul Reap on " ..
          "Drain Soul's target: 31% of your Shadow spell power per Fragment as Shadow damage, and 15% of that to up " ..
          "to 4 other enemies within 8 yards of it. Haunt harvests 2 Fragments when it hits.",
      loop = "Keep Corruption and Unstable Affliction up, then channel Drain Soul; stop it to renew a fading spell.",
      mods = {
        { name = "Bountiful Harvest",
          text = "Each tick of your Corruption harvests 2 Fragments instead of 1." },
        { name = "Agonized Souls",
          text = "Every second tick of your Curse of Agony harvests a Fragment." },
        { name = "Siphoning Harvest",
          text = "Each tick of your Drain Life harvests 2 Fragments." },
        { name = "Unstable Harvest",
          text = "Each tick of your Unstable Affliction harvests 2 Fragments instead of 1." },
        { name = "Haunted Harvest",
          text = "Haunt harvests 5 Fragments instead of 2." },
        { name = "Ravenous Reaping",
          text = "Your Soul Reaps deal 30% more." },
        { name = "Soul Rend",
          text = "Your Soul Reaps hit the other enemies for 45% of their damage instead of 15%." },
        { name = "Final Harvest",
          text = "Your Soul Reaps deal twice as much to an enemy below 35% health." },
        { name = "Haunting Reap",
          text = "Haunt reaps every Fragment you hold, each 30% stronger, instead of harvesting any (this replaces " ..
              "Haunted Harvest)." },
        { name = "Shadow Reaping",
          text = "Shadow Bolt also reaps up to 2 Fragments on its target." },
        { name = "Gathered Souls",
          text = "Each Fragment you reap raises your Shadow damage by 1% for 12 sec, up to 10%." },
        { name = "Soul Echo",
          text = "Each Soul Reap hits its target again 2 sec later for 35% of its damage." },
        { name = "Wailing Souls",
          text = "Every 5th Fragment you reap makes the souls wail: 30% of your Shadow spell power as Shadow damage " ..
              "to up to 5 enemies within 10 yards of the target." },
        { name = "Tormented Souls",
          text = "Each Soul Reap's target also burns for 30% of the reap's damage over 6 sec." },
        { name = "Soul Trance",
          text = "Every 3 Fragments you reap make your next Shadow Bolt within 15 sec instant and 50% stronger." },
      },
      builds = {
        { name = "The Reaper", mods = { "Bountiful Harvest", "Final Harvest", "Soul Echo" },
          text = "Corruption harvests twice as fast, every reap hits again 2 sec later, and reaps double on " ..
              "low-health enemies." },
        { name = "The Wailing Field", mods = { "Bountiful Harvest", "Soul Rend", "Wailing Souls" },
          text = "Corruption harvests twice as fast, and every reap and wail tears through the whole pack." },
        { name = "The Agony", mods = { "Agonized Souls", "Ravenous Reaping", "Tormented Souls" },
          text = "Curse of Agony harvests too, and every reap hits harder and leaves its target burning." },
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
      core = "Throw Glaive's cooldown is 3 sec. Its glaive stays over the first enemy it hits as a Fel Glaive for 8 " ..
          "sec; up to 4 hang at once, and a new one replaces the oldest. Every second each Fel Glaive drops a fel " ..
          "bolt on its enemy: 4.3% of your attack power as Shadow damage, and half that to up to 4 other enemies " ..
          "within 6 yards of it. Each bolt gives you 1 Rage. Eye Beam overcharges your glaives: for 2 sec, as long " ..
          "as its channel, each drops a bolt every 0.25 sec instead, and each glaive's 8 sec starts again. Fel " ..
          "Barrage overcharges them the same way for 3 sec.",
      loop = "Throw Glaive whenever it is ready; Eye Beam once four Fel Glaives hang over your enemies.",
      mods = {
        { name = "Lingering Glaives",
          text = "Your Fel Glaives stay 10 sec instead of 8." },
        { name = "Glaive Legion",
          text = "Throw Glaive's cooldown is 2.5 sec instead of 3." },
        { name = "Ricochet Glaives",
          text = "Every enemy Throw Glaive hits gets a Fel Glaive, not only the first, and up to 5 hang instead of " ..
              "4." },
        { name = "Demonic Glaives",
          text = "During Metamorphosis, your Fel Glaives drop a bolt every 0.5 sec instead of every second." },
        { name = "Vengeful Glaives",
          text = "Vengeful Retreat leaves 2 Fel Glaives over your target, if it is within 30 yards." },
        { name = "Fel Bombardment",
          text = "Fel bolts hit the other enemies for 75% of their damage instead of half." },
        { name = "Searing Bolts",
          text = "Each fel bolt also burns its enemy for 25% of its damage over 4 sec." },
        { name = "Focused Fire",
          text = "A fel bolt deals 30% more to an enemy with no other enemy within 6 yards of it." },
        { name = "Volatile Glaives",
          text = "When a Fel Glaive's time runs out, it bursts: 15% of your attack power as Shadow damage to every " ..
              "enemy within 8 yards of its enemy." },
        { name = "Searing Gaze",
          text = "Each tick of Eye Beam (every 0.2 sec) deals an extra 8% of your attack power." },
        { name = "Lasting Overcharge",
          text = "Eye Beam's overcharge lasts 2 sec longer: 4 sec in all." },
        { name = "Chaos Gaze",
          text = "Eye Beam's cooldown is 20 sec instead of 30." },
        { name = "Barrage Glaives",
          text = "Fel Barrage also hangs a Fel Glaive over up to 3 enemies within 30 yards." },
        { name = "Momentum",
          text = "For 5 sec after Fel Rush, your fel bolts deal 30% more." },
        { name = "Burning Gaze",
          text = "Enemies hit by your Eye Beam take 20% more from your fel bolts for 8 sec." },
      },
      builds = {
        { name = "The Storm of Blades", mods = { "Ricochet Glaives", "Fel Bombardment", "Lasting Overcharge" },
          text = "Up to 5 Fel Glaives over the pack, every bolt splashing harder, and a longer overcharge." },
        { name = "The Siege Engine", mods = { "Demonic Glaives", "Volatile Glaives", "Chaos Gaze" },
          text = "Eye Beam every 20 sec, faster bolts in Metamorphosis, and every glaive bursting when it ends." },
        { name = "The Executioner's Eye", mods = { "Glaive Legion", "Focused Fire", "Lasting Overcharge" },
          text = "Throw Glaive every 2.5 sec at one enemy; bolts hit harder when it stands alone, and overcharges " ..
              "last longer." },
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
          "Arcane, Nature, Shadow or Holy), to your weapons: your Bound Spell. Every melee hit that lands, auto " ..
          "attacks included, also deals a Spellstrike of that school for 42% of your blade power (your spell power " ..
          "for that school, or half your attack power if that is higher). Each melee ability that lands adds a " ..
          "Spellbound stack, up to 15; stacks last 20 sec. Each stack stores 0.5 sec of casting (0.75 sec at 10 or " ..
          "more): your Bound Spell's cast time is cut by what is stored, it spends the stacks it used, and it deals " ..
          "35% of your blade power more for each one (Frostbolt spends 5 to become instant). An instant or " ..
          "channeled Bound Spell spends 2 stacks (it needs 2) for 40% more damage. At 5 stacks you are Attuned: " ..
          "your Spellstrikes gain their school's effect (Fire burns, Frost slows, Arcane criticals add a stack, " ..
          "Nature arcs to a second enemy, Shadow and Holy heal). At 10, Spellsteel: Spellstrikes deal 50% more. At " ..
          "15, Unleashed: your next Bound Spell is instant and free, spends all 15, deals 100% more, and your " ..
          "weapons burst on its target for 250% of your blade power. Your other spells and abilities of the Bound " ..
          "Spell's school deal 25% more (Frostbolt bound: Frost Strike, Howling Blast and Frost Fever).",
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
      loop = "Bind a spell; land melee abilities for stacks; spend them on the Bound Spell, or hold 15 for " ..
          "Unleashed.",
      mods = {
        { name = "Critical Edge",
          text = "A melee ability that lands as a critical hit adds 2 Spellbound stacks instead of 1." },
        { name = "Flurry",
          text = "Each auto attack that lands has a 30% chance to add a Spellbound stack." },
        { name = "Blinkstep",
          text = "Blink, Charge, Intercept, Shadowstep and Fel Rush each add 3 Spellbound stacks (you need one of " ..
              "them)." },
        { name = "Tempered Store",
          text = "Each stack stores 1 sec of casting instead of 0.5 sec (1.25 sec instead of 0.75 at 10 or more " ..
              "stacks)." },
        { name = "Lingering Charge",
          text = "Your Spellbound stacks last 40 sec instead of 20, and Unleashed leaves you 3 stacks instead of " ..
              "none." },
        { name = "Steelcaster",
          text = "A Bound Spell that spends stacks deals extra damage equal to 100% of your attack power (140% for " ..
              "an instant spell's spend, 200% when Unleashed)." },
        { name = "Spell Echo",
          text = "Unleashed casts your Bound Spell again at the same target 1 sec later, for 50% of its damage." },
        { name = "Rebind",
          text = "Unleashed resets Bind Spell School's cooldown, and binding a spell of a different school gives " ..
              "you 2 Spellbound stacks." },
        { name = "Spellcleave",
          text = "Your Spellstrikes also hit up to 2 other enemies within 8 yards of the target for 20% of their " ..
              "damage." },
        { name = "Spellweaver",
          text = "A Bound Spell that spends stacks deals damage as if your spell power were 75% higher (140% of " ..
              "that bonus for an instant spell's spend, 200% when Unleashed)." },
        { name = "Battle Tempo",
          text = "Each time your Bound Spell spends stacks, your attack speed rises by 20% for 6 sec." },
        { name = "Spellsurge",
          text = "Each stack your Bound Spell spends makes your Spellstrikes 4% stronger for 10 sec, up to 40%." },
        { name = "Elemental Rhythm",
          text = "Unleashed deals 30% more when your Bound Spell is of a different school than at your last " ..
              "Unleashed." },
        { name = "Warding Steel",
          text = "Unleashed shields you for 45% of the damage it deals (the spell and the weapon burst) for 10 sec." },
        { name = "Siphoning Edge",
          text = "Your Spellstrikes heal you for 15% of the damage they deal." },
      },
      builds = {
        { name = "The Weaver", mods = { "Critical Edge", "Steelcaster", "Battle Tempo" },
          text = "Spend stacks often on quick Bound Spells, with critical hits filling the store and faster swings " ..
              "after each spend." },
        { name = "The Reservoir", mods = { "Lingering Charge", "Spell Echo", "Warding Steel" },
          text = "Hold your stacks to 15 for Unleashed, which casts twice and shields you." },
        { name = "The Spellsword", mods = { "Tempered Store", "Spellweaver", "Elemental Rhythm" },
          text = "For high spell power: long casts made instant, and Unleashed in a new school each time for 30% " ..
              "more." },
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
      core = "Your poisons and Mutilate build Toxin on an enemy: each Instant Poison hit, Deadly Poison dose, Wound " ..
          "Poison hit and Mutilate adds 1 Toxin, up to 12. Toxin lasts 20 sec, renewed each time more is added. " ..
          "Garrote adds 1 Toxin each time it deals damage. Envenom spends it in a Toxin Burst: 31% of your attack " ..
          "power as Nature damage for each Toxin on its target, 10% more if your Rupture is on it, and 3 Energy " ..
          "back for each Toxin. Every other enemy within 8 yards has its own Toxin burst at 10%. A Venom Cloud then " ..
          "rises where the target stood; 3 sec later it gives every other enemy within 8 yards a dose of your " ..
          "Deadly Poison. Envenom works on any enemy with your poison or Toxin on it. The rune also teaches: Venom " ..
          "Burst in place of Fan of Knives (every enemy within 10 yards takes 10% of your attack power as Nature " ..
          "damage, 2 Toxin and your weapons' poisons); Poison Bomb (35 Energy, 15 sec cooldown: thrown at a spot " ..
          "within 20 yards, a cloud reaching 8 yards for 6 sec that deals 16% of your attack power as Nature damage " ..
          "and 1 Toxin each second to every enemy in it); Lethal Dosage (10 Energy, 45 sec cooldown, melee range: " ..
          "doubles the target's Toxin, up to 12, and sets your Deadly Poison on it to 5 doses); and, if you know " ..
          "Hunger for Blood, Assassin's Edge in its place (15 Energy, 1 min cooldown: for 10 sec each of your Rogue " ..
          "abilities that lands applies every poison you can use, each adding Toxin). A weapon can hold your poison " ..
          "and a Shaman's imbue (Windfury, Flametongue and so on) at once.",
      loop = "Poison your weapons, Mutilate to build Toxin, Envenom to burst it; Poison Bomb and Venom Burst on " ..
          "packs.",
      spells = {
        ["Fan of Knives"] = "Becomes Venom Burst.",
        ["Hunger for Blood"] = "Becomes Assassin's Edge.",
        ["Garrote"] = "Each tick adds a Toxin to its enemy.",
        ["Rupture"] = "Envenom on an enemy bleeding from your Rupture bursts its Toxin 10% more.",
      },
      mods = {
        { name = "Virulent Coating",
          text = "Each Deadly Poison dose adds 2 Toxin instead of 1." },
        { name = "Mutilating Venom",
          text = "Mutilate adds 2 Toxin instead of 1." },
        { name = "Shivved Venom",
          text = "Shiv adds 5 Toxin to its target." },
        { name = "Seeping Venom",
          text = "Your Deadly Poison also adds 1 Toxin each time it deals damage over time (every 3 sec)." },
        { name = "Cruel Venom",
          text = "Each Toxin on an enemy makes your Nature damage to it 1.5% higher (18% at 12 Toxin)." },
        { name = "Lethal Dose",
          text = "The Toxin Burst deals 15% more." },
        { name = "Clinging Cloud",
          text = "The Venom Cloud also gives a dose of your Deadly Poison to the enemy you used Envenom on." },
        { name = "Pandemic",
          text = "After a Toxin Burst, every other enemy within 8 yards gains half of the Toxin you burst (rounded " ..
              "down)." },
        { name = "Spreading Venom",
          text = "Envenom bursts the Toxin on the other enemies within 8 yards at 25% instead of 10%." },
        { name = "Hungering Venom",
          text = "While Assassin's Edge is on you, the Toxin Burst deals 100% more." },
        { name = "Venom Rush",
          text = "The Toxin Burst gives 5 Energy back for each Toxin instead of 3." },
        { name = "Leeching Venom",
          text = "The Toxin Burst heals you for 10% of the damage it deals." },
        { name = "Relentless Venom",
          text = "The Toxin Burst leaves 1 combo point on its target for every 6 Toxin it burst." },
        { name = "Cold Venom",
          text = "Each Envenom takes 15 sec off Cold Blood's cooldown, and Envenom used under Cold Blood bursts the " ..
              "Toxin for 100% more." },
        { name = "Envenomed Blades",
          text = "After each Envenom, your poisons have a 15% higher chance to apply for 6 sec." },
      },
      builds = {
        { name = "The Toxicologist", mods = { "Seeping Venom", "Lethal Dose", "Envenomed Blades" },
          text = "Every Deadly Poison hit adds Toxin, and you spend it in one stronger burst." },
        { name = "The Plague Doctor", mods = { "Virulent Coating", "Pandemic", "Venom Rush" },
          text = "Spread Toxin through a pack and get lots of Energy back from each burst." },
        { name = "The Cutthroat", mods = { "Shivved Venom", "Hungering Venom", "Cold Venom" },
          text = "Shiv for Toxin, then burst it for double damage under Assassin's Edge or Cold Blood." },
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
      core = "Ambush becomes Shadow Ambush (40 Energy): your own Ambush, with its damage, talents and combo points, " ..
          "usable in or out of stealth. In combat it also costs 3 Shades; in Stealth, Vanish or Shadow Dance it " ..
          "costs none. Shades are stacks you hold, up to 5, for 30 sec (renewed when you gain more): Backstab gives " ..
          "2 and Hemorrhage 1. Each Ambush calls a Shadow Clone behind its target for 8 sec (up to 3 at once; a " ..
          "fourth replaces the oldest). The first clone repeats the Ambush for 240% of its damage, then while they " ..
          "stand, clones repeat your auto attacks, Backstabs, Hemorrhages and Eviscerates on that enemy for 85% of " ..
          "their damage, as Shadow damage. Each clone strike also hits up to 2 other enemies within 5 yards of the " ..
          "target for 25% of it. An Ambush from Stealth or Vanish calls two clones. Shadowstep gives 2 Shades and " ..
          "moves your clones to its target.",
      loop = "Backstab and Hemorrhage for Shades, Shadow Ambush at 3 to call a clone, Eviscerate with the combo " ..
          "points.",
      mods = {
        { name = "Deep Shadows",
          text = "You hold up to 8 Shades instead of 5, and they last 60 sec instead of 30." },
        { name = "Quick Shades",
          text = "Backstab gives 3 Shades instead of 2." },
        { name = "Bleeding Shades",
          text = "You gain 1 Shade each time your Rupture deals damage (every 2 sec)." },
        { name = "Stepping Shades",
          text = "Shadowstep makes your next Shadow Ambush cost no Shades." },
        { name = "Unseen Blade",
          text = "Backstab no longer needs you behind your target, but costs 75 Energy instead of 60." },
        { name = "Twin Shadows",
          text = "Each Ambush calls two clones instead of one, but each stays 6 sec instead of 8." },
        { name = "Lasting Clones",
          text = "Clones stay 11 sec instead of 8." },
        { name = "Mirror Edge",
          text = "Clones repeat your auto attacks, Backstabs and Hemorrhages for 130% of their damage instead of " ..
              "85%." },
        { name = "Umbral Sweep",
          text = "Each clone strike hits up to 4 other enemies for 35% instead of 2 for 25%." },
        { name = "Dance of Shadows",
          text = "Shadow Dance lasts 2 sec longer, and each Shadow Ambush during it calls two clones." },
        { name = "Shadow's Fuel",
          text = "Each clone called gives you 7 Energy." },
        { name = "Night's Edge",
          text = "Ambush deals 40% more, and so does its clone's repeat." },
        { name = "Fading Strike",
          text = "Each clone that fades takes 30 sec off Vanish's cooldown." },
        { name = "Clone's Gift",
          text = "Each clone that fades gives you 1 Shade." },
        { name = "Executioner's Shade",
          text = "Clones repeat your Eviscerate for 200% of its damage instead of 85%." },
      },
      builds = {
        { name = "The Mirror Hall", mods = { "Quick Shades", "Lasting Clones", "Clone's Gift" },
          text = "Gather Shades fast and keep clones up longer, so the next Shadow Ambush comes before they fade." },
        { name = "The Umbral Host", mods = { "Unseen Blade", "Umbral Sweep", "Clone's Gift" },
          text = "Backstab from any side while every clone strike hits up to 4 enemies around its target." },
        { name = "The Night Dancer", mods = { "Deep Shadows", "Dance of Shadows", "Night's Edge" },
          text = "Save up to 8 Shades, then use Shadow Dance for stronger Ambushes that call two clones each." },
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
      core = "Whirlwind sets a Steel Cyclone spinning at your target (at you if your target is more than 8 yards " ..
          "away) for 8 sec. You can have 2 at once; a third replaces the oldest. Every second a cyclone cuts every " ..
          "enemy within 5 yards of it for 34% of your attack power as Physical damage, then drifts to another enemy " ..
          "within 15 yards. Your Physical damage bonuses raise the cuts. Heroic Strike and Cleave whip your " ..
          "cyclones: a whip makes a cyclone's next cut deal 100% more, and each cyclone holds up to 2 whips, using " ..
          "one per cut. In Bladestorm your cyclones circle you and cut twice a second. Thunder Clap pulls them to " ..
          "you and whips them. With Sweeping Strikes on, Whirlwind sets two spinning.",
      loop = "Whirlwind on cooldown for cyclones; spend leftover Rage on Cleave or Heroic Strike to whip them.",
      mods = {
        { name = "Long Gale",
          text = "Cyclones spin 10 sec instead of 8." },
        { name = "Wide Gale",
          text = "Cyclones cut enemies within 8 yards instead of 5." },
        { name = "Twin Gale",
          text = "Whirlwind sets two cyclones spinning, but each cuts for 55% of the usual damage." },
        { name = "Rending Gale",
          text = "Cuts deal 25% more to enemies bleeding from your Rend." },
        { name = "Mortal Gale",
          text = "Mortal Strike and Bloodthirst also whip your cyclones, 2 whips each." },
        { name = "Honed Steel",
          text = "Cuts deal 25% more." },
        { name = "Bleeding Steel",
          text = "Each cut makes its enemy bleed for 40% of the cut's damage over 6 sec." },
        { name = "Gathering Storm",
          text = "Each cut makes that cyclone's next cut 8% stronger, up to 56% stronger." },
        { name = "Sunder Steel",
          text = "Each cut puts your Sunder Armor on its enemy, and cuts deal 4% more for each Sunder Armor on it " ..
              "(you need Sunder Armor)." },
        { name = "Executing Steel",
          text = "Cuts deal 60% more to enemies below 35% health." },
        { name = "Storm Rage",
          text = "Each enemy a cut hits gives you 1 Rage, up to 3 Rage a second." },
        { name = "Steel Wind",
          text = "Each cyclone that fades heals you for 2% of your maximum health." },
        { name = "Ceaseless Whirl",
          text = "Each whip takes 1 sec off Whirlwind's cooldown." },
        { name = "Bladestorm's Eye",
          text = "Each cyclone set spinning takes 3 sec off Bladestorm's cooldown." },
        { name = "Death Wind",
          text = "While Death Wish is on you, your cyclones cut 50% more often." },
      },
      builds = {
        { name = "The Hurricane", mods = { "Long Gale", "Honed Steel", "Death Wind" },
          text = "Longer, stronger cyclones that cut faster during Death Wish." },
        { name = "The Maelstrom", mods = { "Wide Gale", "Sunder Steel", "Ceaseless Whirl" },
          text = "Wide cyclones sunder the whole pack, and every whip brings Whirlwind back sooner." },
        { name = "The Bladewind", mods = { "Twin Gale", "Bleeding Steel", "Bladestorm's Eye" },
          text = "Two cyclones per Whirlwind leave enemies bleeding and bring Bladestorm back sooner." },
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
      core = "Exorcism has no cooldown, and it hallows the ground around its target: a Hallowed Ground that reaches " ..
          "8 yards from that spot and lasts 12 sec, renewed by each Exorcism on an enemy inside it. You have one at " ..
          "a time: an Exorcism on an enemy outside it moves it there. Each Exorcism into the ground adds a " ..
          "Sanctity, a stack you hold, up to 5 (kept when the ground moves); Holy Shock and Hammer of Wrath on an " ..
          "enemy in the ground add one too. Judgement on an enemy in the ground, or Holy Wrath from anywhere, " ..
          "detonates it: every enemy in the ground takes 30% of your spell power as Holy damage for each Sanctity, " ..
          "and the Judgement's target takes 50% more. Holy Wrath counts each Sanctity 1.5 times. The detonation " ..
          "spends the Sanctity. While your Consecration lasts, the Hallowed Ground also burns: 5% of your spell " ..
          "power as Holy damage each second to every enemy in it. Your Judgements reach 30 yards.",
      loop = "Exorcism for Sanctity; detonate at 4 or more with Judgement or Holy Wrath; Consecration on cooldown.",
      mods = {
        { name = "Deep Sanctity",
          text = "You can hold up to 8 Sanctity instead of 5." },
        { name = "Searing Exorcism",
          text = "Exorcism also hits every other enemy in the Hallowed Ground for 50% of its damage." },
        { name = "Divine Fervor",
          text = "An Exorcism that lands as a critical hit adds 3 Sanctity instead of 1." },
        { name = "Shocking Hallow",
          text = "Holy Shock on an enemy in the Hallowed Ground adds 3 Sanctity instead of 1 and hits every other " ..
              "enemy in it for 50% of its damage." },
        { name = "Sanctified Consecration",
          text = "Your Consecration burns the Hallowed Ground for 50% more and adds 1 Sanctity every 2 sec." },
        { name = "Exorcist's Wrath",
          text = "The detonation deals 30% more." },
        { name = "Lingering Sanctity",
          text = "A detonation keeps up to 3 of the Sanctity it spent." },
        { name = "Hastened Judgement",
          text = "Each detonation takes 4 sec off your Judgements' cooldown." },
        { name = "Wrath Unleashed",
          text = "Holy Wrath's cooldown is 15 sec shorter, and its detonation counts each Sanctity twice instead of " ..
              "1.5 times." },
        { name = "Judged",
          text = "The Judgement's target takes 150% more from the detonation instead of 50%." },
        { name = "Purging Flames",
          text = "Every enemy the detonation hits burns for 30% of that damage over 6 sec." },
        { name = "Sanctified Wrath",
          text = "Each detonation raises your Holy damage by 3% for each Sanctity it spent, up to 15%, for 10 sec." },
        { name = "Censure",
          text = "Enemies the detonation hits take 15% more Holy damage from you for 8 sec." },
        { name = "Hallowed Echo",
          text = "2 sec after a detonation, every enemy it hit takes 30% of that damage again." },
        { name = "Zealous Exorcism",
          text = "After a detonation, your next 2 Exorcisms add 2 Sanctity each instead of 1." },
      },
      builds = {
        { name = "The Purifier", mods = { "Sanctified Consecration", "Exorcist's Wrath", "Purging Flames" },
          text = "Consecration fills the ground with Sanctity, and every detonation leaves the pack burning." },
        { name = "The Inquisitor", mods = { "Shocking Hallow", "Judged", "Hallowed Echo" },
          text = "Holy Shock fills the ground fast, and Judgement detonates it hard on one enemy, then again 2 sec " ..
              "later." },
        { name = "The Wrathful", mods = { "Searing Exorcism", "Wrath Unleashed", "Zealous Exorcism" },
          text = "Exorcisms hit the whole pack, and Holy Wrath detonates every 15 sec at double Sanctity." },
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
      core = "Spell power powers your Death Knight spells: for Death Coil, Icy Touch, Howling Blast, Death and " ..
          "Decay and your diseases, each point of spell power counts as 3.5 attack power when that is more than " ..
          "your own attack power. Blood Strike infects its target with Blood Plague. Plague Strike (instead of " ..
          "Blood Plague) and Scourge Strike infect it with Rotting Plague: Shadow damage every 3 sec for 15 sec. " ..
          "Each time one of your diseases deals damage, you gain 5 Runic Power and a Wraith rises at your side: " ..
          "Frost Fever raises a Frost Wraith, Blood Plague and Rotting Plague a Shadow Wraith. You hold up to 5 " ..
          "Wraiths (a new one replaces the oldest), and each fades after 30 sec. Icy Touch also raises a Frost " ..
          "Wraith, and Howling Blast one for each enemy it hits that has your Frost Fever (up to 3). Death Coil " ..
          "infects its target with Blood Plague if it has none, and 30% of the time turns a spent rune into a ready " ..
          "Death rune. Each Death Coil hurls your oldest Wraith: it strikes the coil's target for 50% of the coil's " ..
          "damage as Frost or Shadow damage, then bounces to another enemy within 15 yards for 25% of that and " ..
          "gives it its disease (Frost Fever or Blood Plague).",
      loop = "Keep your three diseases up; Death Coil whenever a Wraith waits; Horn of Winter on cooldown.",
      mods = {
        { name = "Hungering Dead",
          text = "When Death Coil lands as a critical hit, its Wraith strikes the target twice." },
        { name = "Plague Wraiths",
          text = "Shadow Wraiths strike 15% harder, and each strike also hits every other enemy within 8 yards for " ..
              "12% of it." },
        { name = "Restless Dead",
          text = "In combat, every Wraith waiting at your side strikes your target every 4 sec for 22% of a hurled " ..
              "Wraith's strike." },
        { name = "Horn of the Dead",
          text = "Horn of Winter makes every Wraith at your side strike your target for 72% of a hurled Wraith's " ..
              "strike, and you keep them." },
        { name = "Frozen Wraiths",
          text = "Frost Wraiths strike 40% harder." },
        { name = "Long Ricochet",
          text = "A hurled Wraith bounces to 2 other enemies instead of 1, each for 40% of its strike instead of " ..
              "25%." },
        { name = "Rebound",
          text = "After bouncing, the Wraith strikes the coil's target again for 25% of its strike." },
        { name = "Reaper's Coil",
          text = "Wraiths strike 60% harder at enemies below 35% health." },
        { name = "Festering Coil",
          text = "Wraiths strike 12% harder for each of your diseases on their enemy (36% with all three)." },
        { name = "Decaying Ricochet",
          text = "Wraiths strike 60% harder at enemies standing in your Death and Decay." },
        { name = "Bitter Frost",
          text = "Each Frost Wraith strike also deals 30% of its damage again as Frost damage over 6 sec." },
        { name = "Soul Harvest",
          text = "Each Wraith strike raises your Frost and Shadow damage by 2% for 10 sec, stacking up to 10%." },
        { name = "Wraith Bomb",
          text = "Every fifth Wraith you hurl also explodes, dealing 51% of a hurled Wraith's strike as Shadow " ..
              "damage to every enemy within 8 yards of its target." },
        { name = "Necrotic Mark",
          text = "Enemies a Wraith strikes take 10% more Frost and Shadow damage from you for 8 sec." },
        { name = "Legion of the Dead",
          text = "Death and Decay makes every Wraith at your side strike every enemy in it for 51% of a hurled " ..
              "Wraith's strike, and you keep them." },
      },
      builds = {
        { name = "The Frost Lich", mods = { "Frozen Wraiths", "Rebound", "Bitter Frost" },
          text = "Hard-hitting Frost Wraiths that strike twice and leave Frost damage over time." },
        { name = "The Plaguelord", mods = { "Restless Dead", "Festering Coil", "Soul Harvest" },
          text = "Keep all three diseases up so waiting Wraiths keep striking and every strike raises your damage." },
        { name = "The Bonecaller", mods = { "Plague Wraiths", "Long Ricochet", "Wraith Bomb" },
          text = "Wraiths bounce to two more enemies and explode in the pack." },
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
      core = "Your Moonfire and Insect Swarm plant Thorns in their enemy each time they deal damage over time: " ..
          "Insect Swarm plants 1, Moonfire 2, up to 5 Thorns on an enemy (they last 20 sec). Your Insect Swarm also " ..
          "spreads: each time it deals damage, it copies itself, for the time it has left, onto the nearest enemy " ..
          "in combat within 10 yards that does not have it. Hurricane strikes once a second, and each strike tears " ..
          "every Thorn out of each enemy it hits: 25% of your Nature spell power as Nature damage for each Thorn. " ..
          "Its first strike also pulls enemies within 15 yards of its center in toward it (not bosses or players).",
      loop = "Moonfire and Insect Swarm on one enemy, let the swarm spread, then Hurricane the pack; renew both.",
      mods = {
        { name = "Moonthorn",
          text = "Your Moonfire plants 3 Thorns each time it deals damage instead of 2." },
        { name = "Swarming Thorns",
          text = "Your Insect Swarm plants 2 Thorns each time instead of 1 on the enemy you cast it on (its spread " ..
              "copies still plant 1)." },
        { name = "Into the Thicket",
          text = "Hurricane's first strike plants 2 Thorns in every enemy within 15 yards of its center." },
        { name = "Briar Ward",
          text = "While your Thorns spell is on you, torn Thorns deal 25% more." },
        { name = "Thorned Typhoon",
          text = "Typhoon plants 3 Thorns in every enemy it hits." },
        { name = "Raging Storm",
          text = "Torn Thorns deal 30% more." },
        { name = "Gale of Thorns",
          text = "Hurricane's own damage is 80% higher against enemies carrying Thorns." },
        { name = "Gathering Storm",
          text = "For each second a Hurricane has lasted, it deals 5% more, both its own damage and the Thorns it " ..
              "tears." },
        { name = "Cyclone of Thorns",
          text = "Thorns torn from an enemy also hit one other enemy within 10 yards of it for 50% of their damage." },
        { name = "Barbed Gale",
          text = "Hurricane's first strike tears the Thorns for double damage." },
        { name = "Festering Thorns",
          text = "Enemies hit by torn Thorns take 10% more Nature damage from you for 8 sec." },
        { name = "Lingering Barbs",
          text = "Torn Thorns deal 40% of their damage again over 6 sec." },
        { name = "Lunar Thorns",
          text = "Thorns torn from an enemy with your Moonfire on it deal 40% more." },
        { name = "Bursting Bramble",
          text = "Every 15th Thorn you tear bursts, dealing 30% of your spell power as Nature damage to every enemy " ..
              "within 10 yards." },
        { name = "Nature's Fury",
          text = "Each Thorn torn raises your Nature damage by 1% for 10 sec, stacking up to 10%." },
      },
      builds = {
        { name = "The Thicket", mods = { "Into the Thicket", "Barbed Gale", "Lingering Barbs" },
          text = "Hurricane pulls the pack in already full of Thorns, tears them twice at once, and leaves damage " ..
              "over time." },
        { name = "The Moonbramble", mods = { "Swarming Thorns", "Raging Storm", "Lunar Thorns" },
          text = "Pile Thorns onto your main target with Moonfire and Insect Swarm, then tear them for much more." },
        { name = "The Tempest", mods = { "Thorned Typhoon", "Cyclone of Thorns", "Bursting Bramble" },
          text = "Typhoon plants Thorns everywhere, and torn Thorns splash and burst through the pack." },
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
      core = "Laying a trap or firing Black Arrow loads Wildfire Bombs into your satchel, up to 4. Immolation Trap, " ..
          "Explosive Trap and Black Arrow load 2; Freezing Trap, Frost Trap, Snake Trap and Explosive Shot load 1. " ..
          "Loaded Bombs last 30 sec, renewed each time you load more. Raptor Strike and Mongoose Bite throw every " ..
          "loaded Bomb at their target in one volley: each Bomb bursts for 64% of your attack power as Fire damage. " ..
          "Every Bomb that bursts takes 1 sec off the cooldowns of your traps and Black Arrow.",
      loop = "Lay traps and Black Arrow to load Bombs; Raptor Strike throws the whole satchel each time it is " ..
          "ready.",
      mods = {
        { name = "Packed Powder",
          text = "Immolation Trap, Explosive Trap and Black Arrow load 3 Bombs instead of 2." },
        { name = "Black Powder",
          text = "Bombs deal 50% more to an enemy with your Black Arrow on it." },
        { name = "Serpent Powder",
          text = "Serpent Sting loads a Bomb when the enemy did not already have your Serpent Sting." },
        { name = "Clipped Fuse",
          text = "Wing Clip loads a Bomb, once every 12 sec." },
        { name = "Primed Shells",
          text = "Arcane Shot loads a Bomb, once every 12 sec." },
        { name = "Shrapnel Bomb",
          text = "Every enemy a Bomb hits also bleeds for 30% of that damage over 6 sec." },
        { name = "Heavy Charge",
          text = "Bombs deal 25% more to the enemy you throw them at." },
        { name = "Wide Blast",
          text = "Each Bomb also hits up to 4 other enemies within 8 yards of its target for 20% of its damage." },
        { name = "Napalm",
          text = "Each volley sets the ground under its target on fire for 6 sec: every second, up to 5 enemies " ..
              "within 6 yards take 3.5% of your attack power as Fire damage." },
        { name = "Serpent Bomb",
          text = "Bombs deal 15% more to an enemy with your Serpent Sting on it, and each volley puts your Serpent " ..
              "Sting on its target and up to 4 other enemies within 8 yards." },
        { name = "Chain Reaction",
          text = "Every Bomb that bursts takes 2.5 sec off your traps and Black Arrow instead of 1 sec." },
        { name = "Cluster Volley",
          text = "Each Bomb deals 20% more for every other Bomb in the same volley (60% more in a volley of 4)." },
        { name = "Trapper's Ambush",
          text = "When one of your traps goes off on an enemy, a free Bomb bursts on it for 50% damage (not " ..
              "Freezing Trap)." },
        { name = "Powder Keg",
          text = "A volley of 3 or more Bombs throws 1 extra Bomb." },
        { name = "Last Rites",
          text = "Bombs deal 50% more to an enemy below 35% health." },
      },
      builds = {
        { name = "The Demolitionist", mods = { "Primed Shells", "Heavy Charge", "Cluster Volley" },
          text = "Arcane Shot helps fill the satchel, and big volleys hit your target much harder." },
        { name = "The Trapline", mods = { "Packed Powder", "Napalm", "Trapper's Ambush" },
          text = "Traps load more Bombs and burst Bombs of their own, while each volley sets the ground on fire." },
        { name = "The Wildfire", mods = { "Primed Shells", "Wide Blast", "Chain Reaction" },
          text = "Bombs splash nearby enemies, and each burst brings your traps back much sooner." },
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
      core = "Blade Dance spins up a Fel Storm where you stand, lasting 6 sec. Eye Beam opens a Greater Fel Storm " ..
          "at its target, lasting 12 sec, that deals 50% more and reaches farther. Up to 3 storms can be up at a " ..
          "time; a new one makes the oldest fade. Every second, each storm strikes every enemy within 5 yards of it " ..
          "(7 for a Greater storm) for 13% of your attack power as Fire damage, then moves to another enemy within " ..
          "10 yards, picking enemies it has not hit yet first. A storm deals 20% more for each different enemy it " ..
          "has hit, up to 5 (100% more).",
      loop = "Blade Dance and Eye Beam on cooldown to raise storms; Chaos Strike in between.",
      mods = {
        { name = "Hurricane",
          text = "Up to 5 storms can be up at a time instead of 3, and Blade Dance's storms last 10 sec instead of " ..
              "6." },
        { name = "Gaze of the Tempest",
          text = "Eye Beam's Greater Fel Storm lasts 20 sec instead of 12." },
        { name = "Immolation Tempest",
          text = "Immolation Aura also spins up a Fel Storm where you stand." },
        { name = "Fel Rush Gale",
          text = "Fel Rush leaves a Fel Storm where your dash ends." },
        { name = "Barrage Storm",
          text = "Each time Fel Barrage fires, every storm strikes at once." },
        { name = "Raging Winds",
          text = "Storms deal 30% more." },
        { name = "Wide Gale",
          text = "Storms strike every enemy within 8 yards instead of 5 (a Greater storm 10 instead of 7)." },
        { name = "Chaos Winds",
          text = "Chaos Strike on an enemy within 8 yards of a storm makes the nearest storm strike at once and " ..
              "last 1 sec longer (up to twice its normal time)." },
        { name = "Searing Winds",
          text = "Every enemy a storm hits burns for 40% of that strike over 6 sec." },
        { name = "Demon Winds",
          text = "Metamorphosis opens a Greater Fel Storm where you stand, and while Metamorphosis lasts, storms " ..
              "strike and move twice a second." },
        { name = "Fel Brand",
          text = "Enemies a storm hits take 8% more damage from you for 3 sec." },
        { name = "Eye in the Storm",
          text = "Each storm that fades takes 6 sec off Eye Beam's cooldown." },
        { name = "Dancing Tempest",
          text = "Each time a storm strikes, it takes 0.3 sec off Blade Dance's cooldown." },
        { name = "Fel Scar",
          text = "A storm that fades bursts, dealing 3% of your attack power as Fire damage for each different " ..
              "enemy it hit (up to 5) to every enemy within 8 yards." },
        { name = "Gathering Storm",
          text = "A storm that has hit 5 different enemies deals 50% more." },
      },
      builds = {
        { name = "The Maelstrom", mods = { "Gaze of the Tempest", "Wide Gale", "Fel Scar" },
          text = "One long Greater storm and wide reach, and every storm bursts on the pack when it fades." },
        { name = "The Dancer", mods = { "Hurricane", "Raging Winds", "Dancing Tempest" },
          text = "Up to five longer storms, and their strikes bring Blade Dance back sooner for more." },
        { name = "The Brand", mods = { "Gaze of the Tempest", "Chaos Winds", "Fel Brand" },
          text = "Chaos Strike makes the storms strike more often, and everything they hit takes 8% more from you." },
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
      core = "Death and Decay turns the ground under it into a Plaguefield, reaching 10 yards, for 30 sec; your " ..
          "next Death and Decay moves it. Enemies in it catch your Frost Fever and Blood Plague and gather Rot, " ..
          "stacks shown on them: each second they gain 1 Rot for each of those two diseases on them (so 2 a " ..
          "second), up to 10. At 10 the Rot is ripe and stops growing. Each second the Rot deals 0.9% of your " ..
          "attack power as Shadow damage for each stack. Blood Boil erupts the Rot of every enemy in the field, " ..
          "wherever you stand; Heart Strike erupts it on the enemies it hits there. An eruption deals 5% of your " ..
          "attack power as Shadow damage for each stack, 30% more if ripe, and the Rot starts over at 0. Rot fades " ..
          "2 sec after an enemy leaves the field.",
      loop = "Death and Decay on the pack, wait 5 sec for ripe Rot, then Blood Boil (Heart Strike for one or two).",
      mods = {
        { name = "Virulent Ground",
          text = "Enemies with both your Frost Fever and Blood Plague gather 3 Rot a second instead of 2." },
        { name = "Desecration",
          text = "Enemies in the Plaguefield take 8% more damage from you." },
        { name = "Festering Ground",
          text = "The Rot deals 10% more for every 5 sec the field has stood, up to 40% more." },
        { name = "Unending Decay",
          text = "Your Death and Decay keeps dealing its damage to enemies in the field for the field's full 30 " ..
              "sec." },
        { name = "Mass Grave",
          text = "The Rot deals 8% more for each enemy in the field beyond the first, up to 32% more." },
        { name = "Boiling Ground",
          text = "Eruptions deal 40% more." },
        { name = "Pestilent Eruption",
          text = "Pestilence also erupts the whole field, for double damage." },
        { name = "Heartrot",
          text = "Heart Strike's eruption deals 60% more." },
        { name = "Seething Eruption",
          text = "Every enemy an eruption hits takes 40% of that damage again over 6 sec." },
        { name = "Bursting Rot",
          text = "Each eruption also deals 1.5 sec worth of the Rot's damage at once to every enemy it hits." },
        { name = "Death's Eruption",
          text = "Death Coil on an enemy in the field erupts the whole field at 16% strength without spending the " ..
              "Rot." },
        { name = "Rotting Blades",
          text = "Heart Strike's eruption hits every enemy in the field instead of only the ones it strikes, and " ..
              "deals 30% more." },
        { name = "Plague Reaper",
          text = "Scourge Strike on an enemy in the field erupts its Rot at 50% strength without spending it." },
        { name = "Grave Hunger",
          text = "The Rot deals 30% more to enemies below 35% health." },
        { name = "Horn of Rot",
          text = "Horn of Winter also erupts the whole field." },
      },
      builds = {
        { name = "The Rotting Earth", mods = { "Virulent Ground", "Bursting Rot", "Horn of Rot" },
          text = "Rot grows faster, every eruption adds a burst of Rot damage, and Horn of Winter erupts too." },
        { name = "The Boiling Grave", mods = { "Mass Grave", "Boiling Ground", "Death's Eruption" },
          text = "The bigger the pack, the harder the Rot hits; Death Coil erupts it between Blood Boils." },
        { name = "The Heart of Rot", mods = { "Desecration", "Heartrot", "Plague Reaper" },
          text = "Focus one enemy: Heart Strike and Scourge Strike erupt the Rot under it." },
      },
    },
}

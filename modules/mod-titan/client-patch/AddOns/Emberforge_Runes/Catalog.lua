-- The Legendary Runes the server builds (src/runes.cpp numbers them; each from its own design doc). The first draft's
-- twenty placeholder runes are gone. Modifiers: 3 per slot, in slot order; keywords: words the panel's search also
-- finds a rune by. retired: taken out while its design is reworked (src/runes.cpp, RETIRED_RUNES): not listed.
EmberforgeRunesCatalog = {
    { id = 22,
      name = "Rune of the Sanctified Paragon",
      role = "Any (Consecration)",
      roles = { "DAMAGER", "HEALER", "TANK" },
      icon = "Ability_Rune_SanctifiedParagon",
      keywords = "paladin holy consecration ground light aura burst pulse threat shield heal",
      slots = { "Presence", "Manifestation", "Covenant" },
      builtFrom = "Consecration",
      spentWith = "Consecration (on and off)",
      resource = "Mana (1% of base a second)",
      core = "Consecration becomes the Sanctified Paragon, an aura you switch on and off: cast Consecration to turn " ..
          "it on (paying its mana and cooldown), and again to turn it off for free. While on, it follows you and " ..
          "costs 1% of your base mana each second, ending if you run out. Every second it deals Holy damage to each " ..
          "enemy within 8 yards: one second of your Consecration's damage plus 15% of your power (your Holy spell " ..
          "power, or half your attack power if higher), 5% more for each other enemy in it (20% more with 4). " ..
          "Turning the aura on bursts for 2 seconds of its damage on every enemy within 8 yards, at most once " ..
          "every 15 sec (so toggling it off and on between attacks does nothing). An enemy that stays in the aura " ..
          "for 3 sec in a row takes 10% more damage from it while it stays in.",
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
        { name = "Rekindled Presence",
          text = "Turning the aura on makes it reach 4 yards farther and hit 15% harder for its first 6 sec." },
        { name = "Tithe of the Throng",
          text = "While the aura hits 3 or more enemies, it costs half as much mana each second." },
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
        { name = "Radiant Pulse",
          text = "Damage: every fifth second the aura pulses with radiance, hitting each enemy in it for double " ..
              "damage. The aura keeps dealing damage." },
        { name = "Paragon's Mercy",
          text = "Healing: the aura no longer deals damage. Every second it heals you and each injured party member " ..
              "in it for 45% of the damage it would deal one enemy, plus 7.2% of your spell power. An ally in it " ..
              "who drops below 35% health is healed at once for three seconds of that healing, once every 8 sec " ..
              "per ally." },
        {
          name = "Bastion of Faith",
          text = "The aura's damage causes 50% more threat, and twice as much on an enemy in it that is not " ..
              "attacking you. Needs Sanctified Condemnation or Radiant Pulse, which keep the aura dealing damage.",
        },
        {
          name = "Weight of the Unworthy",
          text = "An enemy the aura hits 3 seconds in a row moves 15% slower while it stays in the aura. Needs " ..
              "Sanctified Condemnation or Radiant Pulse, which keep the aura dealing damage.",
        },
        {
          name = "Measured Devotion",
          text = "The aura costs 0.75% of your base mana a second instead of 1%.",
        },
        { name = "Dawnward",
          text = "A party member who stays in the aura for 4 sec is shielded for three seconds of the aura's damage " ..
              "for 4 sec, once every 12 sec per ally." },
        { name = "Paragon's Aegis",
          text = "Each time the aura hits 2 or more enemies, it shields you for 6% of your maximum health for 4 " ..
              "sec, once every 15 sec." },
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
          text = "Lightning Bolt deals 20% more, and its arc hits every other enemy within 10 yards for 40% of its " ..
              "damage each, instead of one for 20%." },
        { name = "Supercharge",
          text = "Chain Lightning adds 1 more charge for each enemy it hits, on top of its 2." },
        { name = "Maelstrom Conduit",
          text = "Lightning Bolt adds 2 charges instead of 1 (4 if cast instantly). A Lightning Bolt that crits " ..
              "adds 1 more." },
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
              "your power plus 10% for each charge you hold, and every other enemy in the line for a quarter of " ..
              "that. It uses up no charges." },
        { name = "Chain Fulmination",
          text = "Fulmination deals 20% more, and arcs to every other enemy within 10 yards of its target for " ..
              "30% of its damage each." },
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
          text = "For melee shamans: every Lightning Bolt and time in combat fill the shield, and Fulmination arcs " ..
              "to more enemies." },
      },
    },
    { id = 24,
      name = "Rune of Echoing Thunder",
      role = "Tank (Revenge, Thunder Clap)",
      roles = { "TANK" },
      icon = "Ability_Rune_EchoingThunder",
      keywords = "warrior protection thunder nature shield avoidance dodge parry block revenge thunder clap ward " ..
          "thunderfield strike slow",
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
          "hitting every enemy within 8 yards for 25% of your attack power plus 25% of the Thunder released, " ..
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
        { name = "Rumbling Heart",
          text = "Each attack you fail to dodge, parry or block adds 5% of the blow to your Thunder, once every 2 " ..
              "sec." },
        { name = "Eye of the Storm",
          text = "While you stand in your Thunderfield, attacks you dodge, parry or block add 30% more Thunder." },
        { name = "Reverberating Impact",
          text = "Thunder Clap's Thunder Strike deals 50% of the Thunder released instead of 25%." },
        { name = "Focused Peal",
          text = "Revenge's Thunder Ward is 15% larger." },
        { name = "Deafening Peal",
          text = "Enemies hit by a Thunder Strike attack 4% slower for 6 sec." },
        { name = "Grounding Echo",
          text = "A Thunder Strike on an enemy standing in your Thunderfield also shocks it for 40% of the strike's " ..
              "damage as Nature over 6 sec." },
        { name = "Heavy Peal",
          text = "A Thunder Strike that releases Thunder worth 10% of your maximum health or more also deals 25% of " ..
              "your attack power as Nature damage and slows its target's movement by 25% for 3 sec." },
        { name = "Commanding Thunder",
          text = "Revenge's Thunder Strike deals 10% more and causes twice the threat, and its target deals you 3% " ..
              "less damage for 6 sec." },
        { name = "Sheltering Reverberation",
          text = "Every Thunder Ward, from Revenge or Thunder Clap, absorbs 15% more." },
        { name = "Deafening Impact",
          text = "Enemies with your Thunder Clap's slow on them deal you 4% less physical damage." },
        { name = "Revenge of the Storm",
          text = "Revenge's Thunder Ward is 35% larger. Revenge also gives you 10 Rage, once every 8 sec." },
        { name = "Resounding Ward",
          text = "When a Thunder Ward breaks, you gain Thunder equal to 10% of the damage it absorbed, once every 6 " ..
              "sec." },
      },
      builds = {
        { name = "The Storm Wall", mods = { "Bulwark Thunder", "Reverberating Impact", "Sheltering Reverberation" },
          text = "Block to charge Thunder, then Thunder Clap for a bigger shield and a strike on every enemy." },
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
        { name = "Bursting Spring",
          text = "Riptide on the bearer while the Wellspring is over half full also heals the most injured ally " ..
              "within 10 yards of them for 75% of your spell power, once every 8 sec." },
        { name = "Undying Tide",
          text = "Your Riptide's healing over time on the bearer fills the Wellspring three times as much (540% of " ..
              "each tick)." },
        { name = "Deep Current",
          text = "The release heals 40% more on an ally below half health and 10% more on anyone else." },
        { name = "Split Tributary",
          text = "The release heals 30% more in total, but no single ally gets more than half of it." },
        { name = "Concentrated Current",
          text = "The first ally the release reaches is healed 30% more." },
        { name = "Overflow",
          text = "When a heal would overfill the Wellspring, 70% of what does not fit heals the most injured ally " ..
              "within 12.5 yards of the bearer at once." },
        { name = "Brimming Current",
          text = "A release made while the Wellspring is at least 75% full also heals one more ally, for 25% of " ..
              "the release." },
        { name = "Tidal Shelter",
          text = "Each ally the release heals is also shielded for 25% of that heal for 4 sec." },
        { name = "Long Reach",
          text = "The release reaches 20 yards instead of 12.5 and heals 20% more." },
        { name = "Renewing Current",
          text = "Each ally the release heals is healed for 25% of that heal again over 4 sec." },
        { name = "Ebb and Flow",
          text = "A release that leaves the Wellspring below 10% full makes your next Chain Heal within 6 sec cast " ..
              "50% faster." },
        { name = "Spillway Shield",
          text = "An ally the release heals to full health is shielded for 40% of the overhealing for 4 sec." },
      },
      builds = {
        { name = "The Deep Well", mods = { "Lasting Spring", "Deep Current", "Tidal Shelter" },
          text = "A bigger Wellspring that heals allies in danger harder and shields everyone it reaches." },
        { name = "The Wide River", mods = { "Widening Waters", "Split Tributary", "Renewing Current" },
          text = "The release reaches farther, spreads over more allies and keeps healing them over time." },
        { name = "The Tidecaller", mods = { "Bursting Spring", "Overflow", "Long Reach" },
          text = "Riptide and an overfilled Wellspring heal extra allies, and the release reaches 20 yards." },
      },
    },
    { id = 87,
      name = "Rune of the Rising Tide",
      role = "Healer (Healing Stream Totem, Healing Wave)",
      roles = { "HEALER" },
      icon = "Ability_Rune_RisingTide",
      keywords = "shaman restoration water nature totem healing stream healing wave chain heal " ..
          "tidewell tide surge group",
      slots = { "Tide", "Surge", "Totem" },
      builtFrom = "Your heals on allies near your Tidewell Totem",
      spentWith = "The Tidal Surge as the totem fades",
      resource = "The Tide, up to 3600% of your spell power",
      core = "Healing Stream Totem becomes the Tidewell Totem (20 sec cooldown). It stands for 15 sec and heals as " ..
          "your Healing Stream Totem does. 150% of every heal you cast on an ally within 30 yards of it is stored " ..
          "as Tide, overhealing too (but not your heals over time's): Healing Wave stores 300%. Each Chain Heal " ..
          "jump near it counts as its own heal. The Tide holds up to 3600% of your spell power, and the number on " ..
          "your Tidewell buff shows how full it is, in percent. When the totem fades, or you plant a new one, the " ..
          "Tidal Surge splits the Tide among the 6 most injured allies within 30 yards of it, the most injured " ..
          "getting the most. Totemic Recall takes it back and releases the surge at once, at full strength. A surge " ..
          "from a Tide at least 75% full also restores 2% of their mana to every ally it heals.",
      loop = "Plant the Tidewell where the group stands, heal through it, then let the surge land as damage peaks.",
      mods = {
        { name = "Deep Well",
          text = "The Tide holds up to 5400% of your spell power." },
        { name = "Overflow",
          text = "Overhealing near the totem is stored at 300%, whatever the heal." },
        { name = "Wave Anchor",
          text = "An ally you heal with Healing Wave counts as near the totem wherever they are for 10 sec, and " ..
              "your Healing Waves on them store 450% instead of 300%." },
        { name = "Swift Tide",
          text = "A Healing Wave that crits stores three times as much." },
        { name = "Living Tide",
          text = "The Tidewell Totem's own healing stores Tide too, at 300% of each heal." },
        { name = "Cresting Surge",
          text = "The Tidal Surge reaches up to 8 allies." },
        { name = "Breaking Wave",
          text = "The surge's overhealing on each ally becomes a shield for 8 sec." },
        { name = "Undertow",
          text = "30% of what the surge heals is also dealt as Nature damage, split among the enemies within 10 " ..
              "yards of the totem." },
        { name = "Lingering Swell",
          text = "The 2 most injured allies the surge heals are healed for 40% as much again over 6 sec." },
        { name = "Tidal Recall",
          text = "A surge released by Totemic Recall heals 20% more and takes 10 sec off the Tidewell Totem's " ..
              "cooldown." },
        { name = "Rooted Spring",
          text = "The Tidewell Totem stands for 20 sec." },
        { name = "Wandering Spring",
          text = "The Tidewell Totem follows you, 4 yards behind." },
        { name = "Spring Tide",
          text = "For the last 5 sec before the Tidewell Totem fades, every heal near it stores twice as much." },
        { name = "Cleansing Spring",
          text = "Each surge removes one poison and one disease from every ally it heals." },
        { name = "Spring of Plenty",
          text = "Each surge restores 1% of your maximum mana for every ally it heals." },
      },
      builds = {
        { name = "The Reservoir", mods = { "Deep Well", "Cresting Surge", "Rooted Spring" },
          text = "Fill longer, hold more, flood the whole raid every 20 sec." },
        { name = "The Earthwarden", mods = { "Wave Anchor", "Breaking Wave", "Wandering Spring" },
          text = "Tank healing fills the well wherever you go; the surge shields the group." },
        { name = "The Tidecaller", mods = { "Swift Tide", "Tidal Recall", "Spring Tide" },
          text = "Fill it in a rush at the end and recall the surge exactly when the damage lands." },
      },
    },
    { id = 26,
      name = "Rune of the Wandering Mist",
      role = "Healer (Soothing Mist)",
      roles = { "HEALER" },
      icon = "Ability_Rune_WanderingMist",
      keywords = "monk mistweaver mist nature heal soothing vivify enveloping channel",
      slots = { "Mistflow", "Technique", "Approach" },
      builtFrom = "Your heals on your Soothing Mist target",
      spentWith = "Wandering Mist, Enveloping Mist and Vivify",
      resource = "None",
      core = "While you channel Soothing Mist on an ally, every heal of yours on that ally spills over: a Wandering " ..
          "Mist heals your most injured other ally within 20 yards of them for 180% of that heal. That counts each " ..
          "second of Soothing Mist's own healing, and Vivify, Enveloping Mist or any other heal you cast on them. " ..
          "Vivify and Enveloping Mist cast on your Soothing Mist target go off at once, without breaking the " ..
          "channel. A Wandering Mist that lands on an ally with your Enveloping Mist heals 15% more.",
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
        { name = "Clinging Mist",
          text = "A Wandering Mist on an ally with your Enveloping Mist makes that Enveloping Mist last 2 sec " ..
              "longer (up to 6 sec more per Enveloping Mist), once every 3 sec." },
        { name = "Rippling Mist",
          text = "Every fifth Wandering Mist also heals the most injured ally within 8 yards of its target for " ..
              "150% of it." },
        { name = "Comforting Veil",
          text = "Enveloping Mist cast on your Soothing Mist target also wraps the most injured ally within 20 " ..
              "yards of them in a Lesser Enveloping Mist that heals 90% as much over 6 sec. One at a time." },
        { name = "Vivacious Flow",
          text = "Vivify cast on your Soothing Mist target while you channel heals 15% more." },
        { name = "Peaceful Focus",
          text = "Soothing Mist heals 60% more on an ally who has your Enveloping Mist." },
        { name = "Surging Thread",
          text = "Vivify cast on your Soothing Mist target makes its Wandering Mist heal twice as much, once every " ..
              "6 sec." },
        { name = "Deepening Channel",
          text = "Every fourth second you keep Soothing Mist on the same ally, its Wandering Mist heals twice as " ..
              "much." },
        { name = "Lingering Mist",
          text = "Each Wandering Mist also heals its ally for 15% of it again over 4 sec." },
        { name = "Rolling Mist",
          text = "Starting Soothing Mist on a new ally within 1 sec of ending it on the last one leaves that last " ..
              "ally 4 more seconds of healing at three times Soothing Mist's rate, once every 12 sec." },
        { name = "Jade Shelter",
          text = "Every Wandering Mist also shields its ally for 15% of its healing for 4 sec." },
        { name = "Enveloped Breath",
          text = "A Wandering Mist on an ally with your Enveloping Mist heals 60% more instead of 15%." },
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
    { id = 86,
      name = "Rune of the Crane's Teachings",
      role = "Healer (Monk, Mistweaver: melee healing)",
      roles = { "HEALER" },
      icon = "Ability_Rune_CranesTeachings",
      keywords = "monk mistweaver melee fistweaving tiger palm blackout kick rising sun kick gust mist renewing " ..
          "enveloping spinning crane kick spin crane heal",
      slots = { "Teachings", "Gust", "Rising Mist" },
      builtFrom = "Tiger Palm (a Teaching each)",
      spentWith = "Blackout Kick (a kick and a Gust of Mist each)",
      resource = "Teachings, up to 4",
      core = "Heal with your fists. Each Tiger Palm that hits gives you a Teaching (up to 4; they last 20 sec, " ..
          "renewed each time you gain one). Blackout Kick spends every Teaching and kicks once more for each, " ..
          "every extra kick dealing 60% of its damage. Every kick, the first one too, sends a Gust of Mist to your " ..
          "most injured ally within 30 yards, healing them for 225% of your spell power, 20% more if they have " ..
          "your Renewing Mist. Rising Sun Kick becomes a Rising Mist: every ally within 40 yards with your " ..
          "Renewing Mist or Enveloping Mist is healed for 150% of your spell power, and each of those mists lasts " ..
          "4 sec longer (up to twice its full length). A Blackout Kick that spends a full 4 Teachings makes its " ..
          "gusts heal 30% more. Spinning Crane Kick becomes a Crane Spin: every spin heals each injured ally within " ..
          "8 yards for 40% of your spell power, and a spin that hits 3 or more enemies gives a Teaching (once per " ..
          "Spinning Crane Kick). A gust on an ally whose Renewing Mist has 3 sec or less left renews it for 6 sec.",
      loop = "Tiger Palm to learn, Blackout Kick to send the lessons out as healing gusts, and Rising Sun Kick to " ..
          "swell every Renewing Mist and Enveloping Mist you have laid.",
      mods = {
        { name = "Diligent Student",
          text = "Each Tiger Palm gives 2 Teachings instead of 1, and your Teachings stack up to 6 instead of 4." },
        { name = "Palm of the Crane",
          text = "Tiger Palm also heals your most injured ally within 30 yards for 75% of your spell power." },
        { name = "Patient Lessons",
          text = "Every third Tiger Palm in a row on the same enemy gives 1 more Teaching." },
        { name = "Sharp Lesson",
          text = "A Tiger Palm that crits gives 1 more Teaching and makes your next Gust of Mist heal 20% more." },
        { name = "Quickened Lesson",
          text = "Rising Sun Kick also gives you 2 Teachings." },
        { name = "Twin Gusts",
          text = "Each Gust of Mist also heals your next most injured ally for 40% as much." },
        { name = "Sheltering Gust",
          text = "A Gust of Mist on an ally below 35% health also shields them for 5% of their maximum health for " ..
              "6 sec." },
        { name = "Renewing Gust",
          text = "A Gust of Mist on an ally without your Renewing Mist gives them one for 6 sec. Needs Renewing " ..
              "Mist." },
        { name = "Risen Gust",
          text = "A Gust of Mist on an ally your Rising Mist healed in the last 8 sec heals 40% more." },
        { name = "Crane Wings",
          text = "Each extra kick from a Teaching has a 25% chance to send a second Gust of Mist." },
        { name = "Deep Rising",
          text = "Rising Mist makes your mists last 6 sec longer instead of 4." },
        { name = "Mist Burst",
          text = "Rising Mist heals 5% more for each ally it reaches, up to 50% more." },
        { name = "Rising Echo",
          text = "Each ally Rising Mist heals is healed again for 40% of it over 6 sec." },
        { name = "Cocooning Rise",
          text = "Rising Mist on an ally below 35% health also shields them for 100% of its heal for 6 sec, once " ..
              "every 20 sec per ally." },
        { name = "Turning Wheel",
          text = "Each extra kick from a Teaching takes 1 sec off Rising Sun Kick's cooldown." },
      },
      builds = {
        { name = "The Flurry", mods = { "Diligent Student", "Twin Gusts", "Mist Burst" },
          text = "Long kick chains, two gusts a kick: the raid healer." },
        { name = "The Weaver", mods = { "Palm of the Crane", "Renewing Gust", "Deep Rising" },
          text = "Kicks plant Renewing Mists and Rising Sun Kick keeps them all up." },
        { name = "The Red Crane", mods = { "Sharp Lesson", "Crane Wings", "Turning Wheel" },
          text = "Every lesson a kick: crits teach more, and extra kicks send more gusts and bring Rising Sun " ..
              "Kick back sooner." },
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
      keywords = "paladin retribution holy light crusader echo dawn vow beacon of light judgment mark echo aegis " ..
          "sunfire dawnfire battle healer",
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
        { name = "Aegis",
          text = "Each echo also shields your vowed ally for 75% of your power for 4 sec, and heals for 360% of " ..
              "your power instead of 420%. Its strike stays at 15%." },
        { name = "Sunfire",
          text = "The echo strikes your marked enemy for 80% of your power and heals for 315%. Each strike also " ..
              "burns the marked enemy for 50% of your power as Fire damage over 6 sec." },
        { name = "Dawnwave",
          text = "The echo runs in a line from your vowed ally to your marked enemy, healing up to 3 allies and " ..
              "striking every enemy along it for 70% each. A lone marked enemy takes the full strike." },
        { name = "Sunburst",
          text = "Each echo also heals up to 2 more allies near your vow for 25% of its heal each." },
        { name = "Sacred Ground",
          text = "Each echo leaves holy ground 4 yards around your vowed ally for 4 sec. Every second it heals the " ..
              "most injured ally standing in it for 30% of your power." },
        { name = "Dawnfire",
          text = "The echo's strike deals 50% more as an extra Dawnfire hit, and the most injured ally near your " ..
              "vow is healed for what that extra hit dealt." },
        { name = "Reaffirmation",
          text = "Casting Dawn Vow again on the ally already vowed makes your next echo within 6 sec heal one more " ..
              "ally for 40% of its heal." },
        { name = "Steadfast",
          text = "Holy Shock leaves an afterimage on your vowed ally for 6 sec: the next echo after it goes off a " ..
              "second time at 30% strength." },
        { name = "Passing the Torch",
          text = "Moving your Dawn Vow to a different ally heals them for 90% of your power." },
        { name = "Shared Pilgrimage",
          text = "Once you or your vowed ally have moved 8 yards since the last echo, the next echo heals one more " ..
              "ally for 40% of its heal (the most injured again if no one else is hurt)." },
        { name = "Lasting Dawn",
          text = "Every echo that strikes your marked enemy makes its Dawn Mark last 2 sec longer (up to 6 sec " ..
              "more per mark)." },
        { name = "Searing Vow",
          text = "The first Judgment, Crusader Strike or Holy Shock on an enemy without your Dawn Mark sends an " ..
              "echo even within the 3 sec limit, once every 6 sec." },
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
      role = "Ranged DPS (Mind Flay, Mind Blast, Shadow Word: Death)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_HollowCongregation",
      keywords = "priest shadow mind flay mind blast shadow word: death acolytes congregation sermon last rites " ..
          "summon pets dot",
      slots = { "Congregation", "Sermon", "Rites" },
      builtFrom = "Mind Flay",
      spentWith = "Mind Blast and Shadow Word: Death",
      resource = "Hollow Acolytes, up to 6",
      core = "Mind Flay raises a Hollow Acolyte, a hollowed shadow of yourself, for 20 sec (up to 6 at once; a " ..
          "seventh takes the oldest's place). It follows you and casts Hollow Bolt at your target every 1.5 sec " ..
          "while you are in combat: 8% of your Shadow spell power, 10% more for each of your damage over time " ..
          "effects on that enemy (up to 3). Mind Blast leads their Sermon: each acolyte casts its own Mind Blast " ..
          "at your target, one after another, for 27% of your Shadow spell power, and its 20 sec start over. " ..
          "Shadow Word: Death performs Last Rites: every acolyte is sacrificed, each detonating on the target for " ..
          "55% of your Shadow spell power and half of that on every other enemy within 8 yards. " ..
          "Opener: after 3 sec out of combat, your first Mind Flay of the next pull raises 3 acolytes at once. An " ..
          "opener not used in the first 15 sec of the pull is lost.",
      loop = "Keep your damage over time up, Mind Flay to raise acolytes, Mind Blast on cooldown to keep them, then " ..
          "Shadow Word: Death to sacrifice a full congregation.",
      mods = {
        { name = "Swelling Choir",
          text = "Up to 8 acolytes stand at once instead of 6." },
        { name = "Zealots",
          text = "Your acolytes cast Hollow Bolt every 1 sec instead of 1.5, but last 15 sec instead of 20." },
        { name = "Fervor",
          text = "Each acolyte's Hollow Bolt deals 4% more damage for each other acolyte standing." },
        { name = "Twin Shadows",
          text = "Mind Flay raises 2 acolytes instead of 1, but their Hollow Bolts deal 15% less damage." },
        { name = "Haunted Ground",
          text = "Your acolytes stay where they were raised instead of following you, reach enemies 10 yards " ..
              "farther, and their Hollow Bolts deal 20% more damage." },
        { name = "Unison",
          text = "Your acolytes cast their Sermon all at once, and it deals 25% more damage." },
        { name = "Dissonance",
          text = "Each acolyte casts its Sermon at a different enemy carrying one of your damage over time " ..
              "effects, your target first. Acolytes left over cast at your target." },
        { name = "Accusation",
          text = "Instead of Mind Blast, each acolyte screams in a line through your target, hitting every enemy " ..
              "along it for 80% of the Sermon's damage." },
        { name = "Litany",
          text = "For 6 sec after a Sermon, your acolytes' Hollow Bolts deal 30% more damage." },
        { name = "Procession",
          text = "Each acolyte in a Sermon takes 0.5 sec off Mind Blast's cooldown, up to 3 sec." },
        { name = "Last Word",
          text = "An acolyte whose time runs out detonates on its enemy for half of Last Rites' damage." },
        { name = "Martyrdom",
          text = "Last Rites heals you for 5% of your maximum health for each acolyte sacrificed." },
        { name = "Rising Again",
          text = "Last Rites spares your 2 newest acolytes." },
        { name = "Unholy Detonation",
          text = "Last Rites deals its full damage to every other enemy within 12 yards instead of half within 8." },
        { name = "Void Communion",
          text = "Last Rites finishes Mind Blast's cooldown, and your next Mind Flay raises 3 acolytes." },
      },
      builds = {
        { name = "The Zealous Choir", mods = { "Zealots", "Litany", "Rising Again" },
          text = "Fast-casting acolytes, a Sermon that makes their bolts hit harder, and Last Rites that keeps " ..
              "your newest two." },
        { name = "The Great Congregation", mods = { "Swelling Choir", "Unison", "Void Communion" },
          text = "Eight acolytes, a Sermon all at once, and Last Rites that readies Mind Blast and raises three " ..
              "more." },
        { name = "The Last Rites", mods = { "Twin Shadows", "Accusation", "Unholy Detonation" },
          text = "Raise acolytes two at a time, scream through lines of enemies, and sacrifice them to blast the " ..
              "whole pack." },
      },
    },
    { id = 31,
      name = "Rune of the Shattered Sun",
      role = "Ranged DPS (Fireball, Frostbolt)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_ShatteredSun",
      keywords = "mage fire frost sun dawn dusk eclipse shatter sear moonfrost fireball frostbolt fire blast ice " ..
          "lance frostfire bolt flamestrike blizzard rhythm cycle day night",
      slots = { "Dawn", "Dusk", "Eclipse" },
      builtFrom = "Time: the sun turns on its own",
      spentWith = "Your first Fire or Frost spell in each Eclipse",
      resource = "The sun: Dawn, Dusk and the Eclipse between them",
      core = "A sun turns over you. Your first Fire or Frost spell raises it and shatters it at once; then it " ..
          "turns between Dawn and Dusk, 8 sec each, with a 2 sec Eclipse between them. Dawn: your Fire spells " ..
          "deal 25% more, Fireball casts 20% faster, and each Fireball or Fire Blast sears its target and every " ..
          "enemy within 8 yards of it for 15% of its hit. Dusk: your Frost spells deal 25% more, Frostbolt casts " ..
          "20% faster, and each Frostbolt or Ice Lance strikes its target again as Moonfrost for 40% of its hit. " ..
          "Frostfire Bolt counts as both. The first Fire or Frost spell you cast in the Eclipse shatters the sun: " ..
          "45% of your spell power as Frost damage to every enemy within 10 yards of its target. A Fire spell " ..
          "brings Dawn next, a Frost spell Dusk (Frostfire Bolt, the other half); cast nothing and the sun turns " ..
          "to the other half. Fire Blast and Ice Lance push the sun 3 sec on, once each Dawn or Dusk. After 6 sec " ..
          "out of combat the sun sets.",
      loop = "Fire on a pack at Dawn, Frost on a boss at Dusk; at each Eclipse, the school you cast picks the next " ..
          "half. Stay in the one you like, or swing between them.",
      mods = {
        { name = "Kindling Dawn",
          text = "Each Fireball you cast at Dawn makes your next Fireball that Dawn deal 6% more, up to 30%." },
        { name = "Blazing Dawn",
          text = "Your first Fireball each Dawn is instant." },
        { name = "Wildfire Dawn",
          text = "Dawn sears harder and wider: 18% of the hit, to every enemy within 10 yards of the target." },
        { name = "Warm Dawn",
          text = "Dawn mends you for 1% of your maximum health every second." },
        { name = "Midsummer",
          text = "Your Fire spells deal 35% more at Dawn instead of 25%." },
        { name = "Deep Dusk",
          text = "Moonfrost strikes for 60% of the hit instead of 40%." },
        { name = "Howling Dusk",
          text = "Your first Ice Lance each Dusk also strikes every other enemy within 8 yards of its target " ..
              "for its full damage." },
        { name = "Shattering Dusk",
          text = "Moonfrost also bursts on every other enemy within 8 yards of its target for 25% of its damage." },
        { name = "Twilight Ward",
          text = "Dusk shields you for 10% of your maximum health for 8 sec as it begins." },
        { name = "Midwinter",
          text = "Your Frost spells deal 50% more at Dusk instead of 25%." },
        { name = "Long Eclipse",
          text = "The Eclipse lasts 3 sec and keeps both halves' 25% through it, and the first two spells you " ..
              "cast in it each shatter the sun." },
        { name = "Burning Ice",
          text = "The shatter leaves burning ice 8 yards around it for 4 sec, dealing 12% of your spell power as " ..
              "Frost damage each second to every enemy in it." },
        { name = "Total Eclipse",
          text = "Every third shatter deals 100% more damage." },
        { name = "Orbiting Shards",
          text = "The shatter leaves 3 shards orbiting you for 10 sec: each Fireball, Fire Blast, Frostbolt, Ice " ..
              "Lance or Frostfire Bolt that hits sends one at its target for 40% of your spell power." },
        { name = "Frostfire Eclipse",
          text = "Frostfire Bolt deals 30% more, and when it shatters the sun the shatter deals 50% more." },
      },
      builds = {
        { name = "The Long Night", mods = { "Midsummer", "Deep Dusk", "Orbiting Shards" },
          text = "For one enemy: live at Dusk, where every Frostbolt strikes twice, and each shatter leaves shards " ..
              "for your next hits." },
        { name = "The Wildfire", mods = { "Wildfire Dawn", "Shattering Dusk", "Burning Ice" },
          text = "For a pack: Dawn sears everything near your target, Moonfrost bursts through them at Dusk, and " ..
              "each shatter leaves burning ice." },
        { name = "The Frostfire Mage", mods = { "Blazing Dawn", "Midwinter", "Frostfire Eclipse" },
          text = "Frostfire Bolt is always in season: shatter with it for 50% more, an instant Fireball each " ..
              "Dawn, and a hard Dusk." },
      },
    },
    { id = 32,
      name = "Rune of the Spectral Blade",
      role = "Melee DPS (Rogue)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_SpectralBlade",
      keywords = "rogue phantom shadow assassin finisher combo points eviscerate bleed physical mark twin " ..
          "execute energy heal",
      slots = { "Execution Style", "Timing", "Aftermath" },
      builtFrom = "Your combo points",
      spentWith = "Eviscerate",
      resource = "Phantom strikes",
      core = "Eviscerate calls a phantom assassin behind its target. 0.6 sec after Eviscerate it strikes that enemy " ..
          "for 70% of Eviscerate's damage and sweeps every other enemy within 8 yards of it for 15% of its " ..
          "strike. It cannot land critical hits and does not trigger your other effects, poisons included. More " ..
          "combo points mean a bigger Eviscerate, so a bigger phantom. Each phantom strike makes your next " ..
          "ability that gives a combo point within 6 sec cost 10 less Energy. Reaching 5 combo points marks your target for 6 sec: the phantom uses up the mark to " ..
          "deal 25% more.",
      loop = "Build combo points, then Eviscerate: your blow first, the phantom's a moment later.",
      mods = {
        { name = "Executioner",
          text = "The phantom deals 30% more damage: 91% of Eviscerate's damage." },
        { name = "Thousand Cuts",
          text = "The phantom strikes 3 times, 0.2 sec apart, for 81% of Eviscerate's damage in all. Each cut " ..
              "sweeps nearby enemies too." },
        { name = "Shadow Cleave",
          text = "The phantom's sweep hits the other enemies for 20% of its strike (14% of Eviscerate's damage " ..
              "each) instead of 15%." },
        { name = "Shadow Twin",
          text = "A 5-combo-point Eviscerate calls a second phantom at another enemy within 10 yards. It strikes " ..
              "0.6 sec later for 60% of the first phantom's strike and sweeps too." },
        { name = "Coup de Grace",
          text = "The phantom deals 50% more to an enemy below 35% health." },
        { name = "Fatal Opening",
          text = "The phantom strikes 0.1 sec after Eviscerate instead of 0.6." },
        { name = "Perfect Ambush",
          text = "The phantom waits 2 sec instead of 0.6, then strikes 30% harder: 91% of Eviscerate's damage." },
        { name = "Open Wound",
          text = "Instead of striking, the phantom opens a bleed: 348% of Eviscerate's damage over 4 sec, on its " ..
              "sweep targets too. A new bleed refreshes the old one rather than stacking." },
        { name = "Second Shadow",
          text = "3 sec after its strike, the phantom strikes its target once more for 40% of its first strike, " ..
              "without the sweep." },
        { name = "Cutthroat Tempo",
          text = "A phantom strike makes your next ability that gives a combo point within 6 sec give 1 more." },
        { name = "Death Follows",
          text = "If its target dies before the phantom strikes, it strikes the nearest enemy within 10 yards " ..
              "instead." },
        { name = "Vanishing Act",
          text = "Each phantom strike gives you 30% more movement speed for 3 sec." },
        { name = "Marked for Murder",
          text = "Your 5-combo-point mark makes the phantom deal 40% more instead of 25%, and lasts 10 sec instead " ..
              "of 6." },
        { name = "Blood Price",
          text = "A phantom strike heals you for 3% of your maximum health for each enemy it hits, 12% at most. " ..
              "Once every 6 sec." },
        { name = "Lingering Edge",
          text = "A phantom strike makes your next Eviscerate within 6 sec deal 20% more, and so its phantom too." },
      },
      builds = {
        { name = "The Headsman", mods = { "Executioner", "Perfect Ambush", "Marked for Murder" },
          text = "One enemy: reach 5 combo points to mark it, then a slower, much bigger phantom strike." },
        { name = "The Shadow Dance", mods = { "Shadow Cleave", "Fatal Opening", "Death Follows" },
          text = "The phantom strikes at once, sweeps the pack, and moves on if its target dies." },
        { name = "The Bleeding Edge", mods = { "Thousand Cuts", "Open Wound", "Vanishing Act" },
          text = "The phantom leaves a big bleed on every enemy it reaches, and you run faster after each strike." },
      },
    },
    { id = 33,
      name = "Rune of the Wild Hunt",
      role = "DPS (Hunter, with a pet)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_WildHunt",
      keywords = "hunter pet beast spectral wolf companion summon kill command multi-shot bestial wrath bleed " ..
          "physical pack pounce",
      slots = { "Spectral Beast", "The Hunt", "Final Attack" },
      builtFrom = "Your pet",
      spentWith = "Kill Command, Bestial Wrath, Multi-Shot",
      resource = "Spectral Beasts, up to 8",
      core = "Kill Command, besides its normal effect on your pet, unleashes a Spectral Beast, a ghostly copy of " ..
          "your pet, on your pet's enemy (else your target) for 10 sec. Multi-Shot sends a Spectral Beast at each " ..
          "enemy it hits, also for 10 sec. Each beast bites its prey every 1.5 sec for 11% of your ranged attack " ..
          "power and tears every other enemy within 5 yards of it for 90% as much. Up to 8 hunt at once; a new " ..
          "one sends the oldest away. When its prey dies, a beast hunts on: your target, else the nearest enemy. " ..
          "Beasts need a living pet. During Bestial Wrath, Kill Command's cooldown drops to 5 sec, and a beast that " ..
          "hunts for 4 sec joins every second. A beast's bite deals 15% more to your pet's enemy. Multi-Shot " ..
          "hitting a beast's prey makes the next bite on it within 6 sec deal 20% more.",
      loop = "Multi-Shot and Kill Command whenever they are ready; Bestial Wrath to unleash the whole pack.",
      mods = {
        { name = "Alpha Predator",
          text = "Spectral Beasts bite and tear 25% harder." },
        { name = "Pack Ravager",
          text = "A beast's tear reaches enemies within 8 yards instead of 5 and deals 100% of its bite " ..
              "instead of 90%." },
        { name = "Ghostfang",
          text = "Each bite and tear also makes its enemy bleed for 10% of it every second for 4 sec. A new bleed " ..
              "refreshes the old one rather than stacking." },
        { name = "Pack Leader",
          text = "A beast's bite deals 50% more to your pet's enemy instead of 15%." },
        { name = "Pack Tactics",
          text = "Each other Spectral Beast hunting the same enemy makes a beast bite it 5% harder, 25% at most." },
        { name = "Fixed Prey",
          text = "Spectral Beasts bite the first enemy they were sent at 20% harder (they still hunt on when it " ..
              "dies)." },
        { name = "Long Hunt",
          text = "Spectral Beasts hunt for 14 sec instead of 10, and Bestial Wrath's beasts for 6 sec instead of 4." },
        { name = "Scattering Volley",
          text = "Multi-Shot hits every enemy, sending a beast at each." },
        { name = "Volley Hunt",
          text = "Multi-Shot's stronger next bite deals 80% more instead of 20%." },
        { name = "Call of the Pack",
          text = "Kill Command sends all your beasts to your pet's enemy, and each one's next bite there deals 30% " ..
              "more. Once every 6 sec." },
        { name = "Final Pounce",
          text = "As a Spectral Beast's time runs out, it pounces for 150% of a bite, tearing nearby enemies too." },
        { name = "Frenzied Farewell",
          text = "As a Spectral Beast's time runs out, it bites 4 times in a quick flurry, each 40% of a bite and " ..
              "each tearing too." },
        { name = "Parting Howl",
          text = "As a Spectral Beast's time runs out, Multi-Shot's cooldown drops by 1 sec." },
        { name = "Return to Master",
          text = "As a Spectral Beast's time runs out, it pounces on your pet's enemy for 45% of your ranged attack " ..
              "power, and every other enemy within 5 yards of it for half that." },
        { name = "Spirit Bond",
          text = "As a Spectral Beast's time runs out, it melts into your pet: your pet heals 8% of its maximum " ..
              "health and deals 10% more damage for 6 sec, stacking up to 3 times." },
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
      keywords = "mage arcane blast missiles evocation mana pressure unbound echo burst ripple",
      slots = { "Pressure", "Steering", "Unbound" },
      builtFrom = "Arcane Blast",
      spentWith = "Arcane Missiles",
      resource = "Pressure, up to 60% (your mana spent)",
      core = "Pressure raises your Arcane damage by up to 60% as your mana falls: none at full mana, all of it at " ..
          "20% mana or less (the buff shows the bonus as its stacks). Arcane Blast burns 4% of your maximum " ..
          "mana, 1.5% more for each of its own stacks, and can't be cast without it. Arcane Missiles costs no " ..
          "mana and is your spell for the bottom: at 20% mana or less it deals 30% more and each missile gives " ..
          "3% of your maximum mana back, never lifting you above 20% (so Pressure stays whole); above 20% it " ..
          "gives nothing back. Arcane Blast and Arcane Missiles deal 20% more. Evocation becomes Mind Unbound " ..
          "(1 min cooldown): it restores all your mana, and for 10 sec your " ..
          "Arcane spells cost nothing, Arcane Blast is instant, echoes for 100% of its damage and strikes every " ..
          "other enemy within 10 yards of its target for 50%, and Pressure holds at 60%.",
      loop = "Arcane Blast until you are at the bottom (20% mana), then Arcane Missiles while you stay there: " ..
          "it hits harder and keeps you there. When Mind Unbound is ready, use it to refill for a burst of " ..
          "free, instant, echoing Arcane Blasts, then Blast back down.",
      mods = {
        { name = "Steep Descent",
          text = "Pressure reaches its full 60% at 40% mana instead of 20%." },
        { name = "Brink",
          text = "At 10% mana or less, Pressure gives 20% more on top (80% in all)." },
        { name = "Overdraw",
          text = "At 10% mana or less, Arcane Blast burns no mana: each cast costs 4% of your maximum health " ..
              "instead (not below 35% health)." },
        { name = "Last Reserve",
          text = "Falling to 20% mana or less fires a free 5-missile Arcane Missiles volley at your target, with " ..
              "the bottom's bonus and mana return. Once every 20 sec." },
        { name = "Deep Focus",
          text = "Below 50% mana, Arcane Blast casts 20% faster." },
        { name = "Splitting Missiles",
          text = "Each Arcane Missile also hits another enemy within 8 yards of its target for 40% of its damage." },
        { name = "Arcane Ripple",
          text = "At 3 or more stacks, Arcane Blast also strikes every other enemy within 8 yards of its target for " ..
              "35% of its damage." },
        { name = "Downward Spiral",
          text = "Above 20% mana, Arcane Missiles deals 15% more and each missile burns 2% of your maximum mana." },
        { name = "Heavy Blast",
          text = "Arcane Blast burns 2% more of your maximum mana for each of its own stacks (3.5% in all) and " ..
              "deals 8% more for each of them." },
        { name = "Restful Missiles",
          text = "At the bottom, each Arcane Missile gives 4% of your maximum mana back instead of 3%." },
        { name = "Long Unbound",
          text = "Mind Unbound lasts 15 sec instead of 10." },
        { name = "Perfect Echo",
          text = "Mind Unbound's echoes deal 150% of Arcane Blast's damage instead of 100%." },
        { name = "Unbidden Mind",
          text = "Falling to 10% mana or less in combat while Mind Unbound is ready unleashes it on its own (its " ..
              "cooldown starts)." },
        { name = "Collapse",
          text = "As Mind Unbound ends, it collapses on your target: 150% of your spell power as Arcane damage to " ..
              "it and every enemy within 10 yards." },
        { name = "Mind Rush",
          text = "Each Arcane Missiles channel you finish at 20% mana or less takes 5 sec off Mind Unbound's " ..
              "cooldown." },
      },
      builds = {
        { name = "The Brink", mods = { "Overdraw", "Heavy Blast", "Long Unbound" },
          text = "Live at the bottom of your mana: heavy Arcane Blasts paid in health, a long Mind Unbound." },
        { name = "The Storm", mods = { "Steep Descent", "Arcane Ripple", "Collapse" },
          text = "Full Pressure from 40% mana for rippling Arcane Blasts, and Mind Unbound ends in a collapse on " ..
              "the pack." },
        { name = "The Rush", mods = { "Brink", "Downward Spiral", "Mind Rush" },
          text = "Missiles that drive you down fast and bring Mind Unbound back sooner, with Brink's extra Pressure " ..
              "near empty." },
      },
    },
    { id = 35,
      name = "Rune of the Splintered Crown",
      role = "Ranged DPS (Mage, Frost)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_SplinteredCrown",
      keywords = "mage frost frostbolt icicle ice shard splinter shatter crown ice lance volley echo crystal " ..
          "splitting swift freeze frostbite slow frozen field avalanche cold front",
      slots = { "Formation", "Winter", "Arctic Force" },
      builtFrom = "Frostbolt",
      spentWith = "Ice Lance",
      resource = "Splinters, up to 15",
      core = "A Frostbolt that hits forms 2 Icicles above you: 1 sec later they strike the same enemy for 30% of " ..
          "that Frostbolt's damage each. It also adds 2 Splinters to your crown, 4 on a critical strike, shown as " ..
          "Icicles in the ring above your head. With the crown already full (15), a Frostbolt looses 2 more " ..
          "Icicles instead. Ice Lance looses the crown: one Icicle for each Splinter, 36% of your power each, and " ..
          "each one shatters onto every other enemy within 8 yards of its target for 10%. Your power is your " ..
          "Frostbolt: the average of its recent hits, so every talent and critical strike that grows Frostbolt " ..
          "grows the crown (never less than an untalented Frostbolt). Loosing a full crown makes your next " ..
          "Frostbolt instant, and it " ..
          "adds 4 Splinters. Out of combat the crown refills itself in 3 sec, so every fight opens with it full.",
      loop = "Frostbolt fills the crown and powers it; Ice Lance looses it all into one enemy.",
      mods = {
        { name = "Shard Volley",
          text = "Ice Lance with fewer than 5 Splinters keeps them: instead it adds 3 Splinters and looses 3 " ..
              "Icicles at its target, 14% of your power each." },
        { name = "Frozen Echo",
          text = "Each Icicle a Frostbolt forms adds a Splinter when it strikes." },
        { name = "Crystal Burst",
          text = "A critical Frostbolt forms 4 Icicles instead of 2." },
        { name = "Splitting Bolt",
          text = "A Frostbolt that hits also forms an Icicle over one other enemy within 8 yards: 1 sec later it " ..
              "strikes that enemy for 30% of the Frostbolt's damage and adds a Splinter." },
        { name = "Swift Formation",
          text = "Frostbolt casts 0.1 sec faster for every 3 Splinters in your crown (0.5 sec faster at 15)." },
        { name = "Glacial Spear",
          text = "Frostbolt's Icicles deal 50% more: 45% of the Frostbolt's damage each." },
        { name = "Splintering Ice",
          text = "Your other Icicles shatter too, not only the crown's: each also hits every other enemy within 8 " ..
              "yards for 35% of its damage. With no other enemy that close, it deals 30% more instead." },
        { name = "Permafrost",
          text = "Your Icicles and shatters slow their enemy by 20% for 3 sec and deal 25% more to a slowed enemy." },
        { name = "Deepening Frostbite",
          text = "Your Icicles leave Frostbite for 6 sec, stacking up to 5 times: your Frostbolt and Ice Lance deal " ..
              "10% more to that enemy for each stack (50% more at 5)." },
        { name = "Shatter",
          text = "A critical Frostbolt freezes its target for 2 sec (bosses are slowed by 50% instead). Your " ..
              "Icicles and shatters deal double damage to a frozen enemy, and 50% more to one below 35% health." },
        { name = "Avalanche",
          text = "The crown's Icicles deal 50% more: 54% of your power each." },
        { name = "Shatterpoint",
          text = "The crown's shatters deal 60% more: 16% of your power onto every enemy near the target." },
        { name = "Frozen Field",
          text = "Loosing a full crown freezes the ground under the target for 6 sec: enemies within 8 yards take " ..
              "8% of your power every second and are slowed by 50%." },
        { name = "Refreeze",
          text = "After you loose a full crown, the next one starts with 5 Splinters." },
        { name = "Cold Front",
          text = "Loosing a full crown makes your next 3 Frostbolts instant instead of 1, and each adds 4 Splinters." },
      },
      builds = {
        { name = "The Avalanche", mods = { "Splitting Bolt", "Splintering Ice", "Shatterpoint" },
          text = "Frostbolts split across the pack fill the crown, then shatter it across them all." },
        { name = "The Spear", mods = { "Crystal Burst", "Deepening Frostbite", "Cold Front" },
          text = "One enemy: Frostbolt, Ice Lance, three instant Frostbolts, again." },
        { name = "The Deep Freeze", mods = { "Frozen Echo", "Shatter", "Frozen Field" },
          text = "Critical Frostbolts freeze the pack's front; loose the crown onto the frozen enemies." },
      },
    },
    { id = 84,
      name = "Rune of Arctic Ascension",
      role = "Ranged DPS (Mage, Frost: AoE)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_ArcticAscension",
      keywords = "mage frost blizzard glacial storm tempest tornado frostbite guardian water elemental deep freeze " ..
          "arctic ascension shatter aoe pack ice",
      slots = { "Storm", "Guardian", "Ascension" },
      builtFrom = "Glacial Storm (Frostbite on every enemy it strikes)",
      spentWith = "Glacial Guardian's shatter",
      resource = "Frostbite, up to 4 stacks (12%)",
      core = "Blizzard becomes Glacial Storm (6 sec cooldown; each cast takes 5 sec off Glacial Guardian's): a " ..
          "storm of ice rises on your target and rages " ..
          "through enemies for 12 sec, up to 2 at a time. Every second it deals 15% of your Frost spell power as " ..
          "Frost damage to every enemy within 6 yards and gives each a stack of Frostbite (3% more damage taken " ..
          "from you, up to 4 stacks, 6 sec), then rages on to an enemy it has not struck. Glacial Guardian (1 min) " ..
          "crashes down on your target: 60% of your spell power to every enemy within 10 yards, frozen 2 sec " ..
          "(bosses slowed). It stands 15 sec, dragging the group to its feet and slamming every 3 sec for 30% (10% " ..
          "more for each Frostbite stack), and your storms rage only around it. As it ends it shatters: each enemy " ..
          "near it takes 15% of the damage you dealt it while it stood. Arctic Ascension (2 min) lifts you for 20 " ..
          "sec: a storm falls on the densest group at once and every 5 sec (the Guardian's while it stands), " ..
          "beyond your limit of 2. The rune teaches Glacial Guardian and Arctic Ascension even without Summon " ..
          "Water Elemental or Deep Freeze.",
      loop = "Glacial Storm the pack, drop the Glacial Guardian on it, ascend, and let it shatter.",
      mods = {
        { name = "Raging Squall",
          text = "Your Glacial Storms last 18 sec instead of 12." },
        { name = "Widening Gyre",
          text = "Your Glacial Storms strike every enemy within 9 yards instead of 6." },
        { name = "Deep Frostbite",
          text = "Frostbite stacks up to 5 times at 4% a stack (20% in all) instead of 4 times at 3%." },
        { name = "Twin Gale",
          text = "Up to 3 Glacial Storms at a time instead of 2, and Glacial Storm comes back 2 sec sooner." },
        { name = "Biting Gale",
          text = "Your Glacial Storms deal 4% more to an enemy for each stack of Frostbite on it." },
        { name = "Eternal Watch",
          text = "Your Glacial Guardian stands 20 sec instead of 15." },
        { name = "Iron Grip",
          text = "Your Glacial Guardian slams every 2 sec instead of 3, and reaches 15 yards instead of 10." },
        { name = "Glacial Cataclysm",
          text = "Your Glacial Guardian's shatter deals 30% of the damage you did instead of 15%." },
        { name = "Cold Heart",
          text = "When your Glacial Guardian shatters, Glacial Storm is ready again and a storm rises where it " ..
              "stood." },
        { name = "Bulwark of Winter",
          text = "While your Glacial Guardian stands, you take 20% less damage." },
        { name = "Endless Winter",
          text = "Arctic Ascension lasts 25 sec instead of 20." },
        { name = "Blizzard Unbound",
          text = "During Arctic Ascension a storm falls every 3 sec instead of 5." },
        { name = "Frozen Throne",
          text = "Arctic Ascension makes Glacial Guardian ready again." },
        { name = "Absolute Zero",
          text = "The first strike of each storm Arctic Ascension drops gives full Frostbite." },
        { name = "Final Whiteout",
          text = "As Arctic Ascension ends, every Glacial Storm collapses: 150% of your spell power as Frost " ..
              "damage to every enemy within 8 yards of it." },
      },
      builds = {
        { name = "The Tempest", mods = { "Twin Gale", "Iron Grip", "Blizzard Unbound" },
          text = "Three storms, a Guardian that slams faster and wider, and a storm every 3 sec while ascended." },
        { name = "The Executioner", mods = { "Deep Frostbite", "Glacial Cataclysm", "Absolute Zero" },
          text = "Frostbite to 20% at once, then a shatter twice as hard: one group, gone." },
        { name = "The Long Winter", mods = { "Raging Squall", "Eternal Watch", "Endless Winter" },
          text = "Everything lasts longer: storms 18 sec, the Guardian 20, Ascension 25." },
      },
    },
    { id = 85,
      name = "Rune of the Flame Speaker",
      role = "Ranged DPS (Mage, Fire: AoE)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_FlameSpeaker",
      keywords = "mage fire flamestrike blast wave dragon's breath word of flame eruption brand inferno " ..
          "sermon ash ground sigil aoe pack",
      slots = { "Word", "Eruption", "Sermon" },
      builtFrom = "Flamestrike (a Word of Flame each)",
      spentWith = "Blast Wave (every Word erupts)",
      resource = "Words of Flame, up to 3",
      core = "Flamestrike lays a Word of Flame where it lands: a burning sigil 8 yards across that lasts 12 sec, " ..
          "up to 3 at once (a 4th takes the oldest's place). Every second it deals 4.5% of your Fire spell power " ..
          "as Fire damage to every enemy in it. Blast Wave speaks them: every Word within 30 yards erupts for 60% " ..
          "of your spell power to every enemy in it and grows 2 yards (3 times at most); the Words stay. " ..
          "Dragon's Breath becomes the Inferno Sermon (1.5 min), taught even without " ..
          "Dragon's Breath: a cone of fire 12 yards ahead for 100% of your spell power to every enemy in it, and " ..
          "a Word under them at once. For 10 sec your Flamestrike is instant and your Words burn twice as fast.",
      loop = "Keep 3 Words under the pack with Flamestrike, Blast Wave to make them " ..
          "erupt, and the Inferno Sermon to flood the ground with instant Flamestrikes.",
      mods = {
        { name = "Wide Words",
          text = "Your Words of Flame are 11 yards across instead of 8." },
        { name = "Last Words",
          text = "A Word that a new one takes the place of erupts as it goes, for half an eruption." },
        { name = "Fourth Word",
          text = "Up to 4 Words of Flame at once instead of 3." },
        { name = "Searing Ground",
          text = "Enemies in your Words of Flame move 40% slower." },
        { name = "Kindled Ground",
          text = "A Word of Flame burns 6% harder for each second it has burned, up to 60%." },
        { name = "Chain Eruption",
          text = "An erupting Word sets off another Word within 10 yards of it once more, for half." },
        { name = "Molten Burst",
          text = "Eruptions deal 30% more damage." },
        { name = "Echoing Speech",
          text = "Blast Wave's cooldown is 30% shorter." },
        { name = "Searing Brand",
          text = "An eruption brands the healthiest enemy in the Word: it burns for 50% of the eruption over 6 " ..
              "sec. A new brand refreshes the old one rather than stacking." },
        { name = "Pillar of Flame",
          text = "An eruption leaves a pillar of flame for 3 sec: 10% of your spell power every second to every " ..
              "enemy within 4 yards." },
        { name = "Long Sermon",
          text = "The Inferno Sermon lasts 15 sec instead of 10." },
        { name = "Dragon Tongue",
          text = "The Sermon's cone sets its enemies burning for 60% of its hit more over 6 sec." },
        { name = "Ashen Litany",
          text = "During the Sermon, each enemy that dies in one of your Words lays a small Word under it (5 " ..
              "yards, 6 sec) that does not count toward your limit." },
        { name = "Final Word",
          text = "As the Sermon ends, every Word erupts twice." },
        { name = "Sermon of Ash",
          text = "The Inferno Sermon makes Blast Wave ready again." },
      },
      builds = {
        { name = "The Choir", mods = { "Fourth Word", "Echoing Speech", "Final Word" },
          text = "Four Words, spoken often, and a double eruption to close the Sermon." },
        { name = "The Firebrand", mods = { "Last Words", "Pillar of Flame", "Long Sermon" },
          text = "Words that erupt on their way out and pillars after every eruption." },
        { name = "The Ashbringer", mods = { "Kindled Ground", "Searing Brand", "Ashen Litany" },
          text = "Brands on the toughest enemies, and more Words wherever the pack falls." },
      },
    },
    { id = 36,
      name = "Rune of Phoenix Wake",
      role = "Ranged DPS (Mage, Fire: single target)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_PhoenixWake",
      keywords = "mage fire pyroblast fire blast fireball combustion phoenix kindling hot streak charges rise " ..
          "wake burst crit single target",
      slots = { "Kindling", "Pyroblast", "Rise" },
      builtFrom = "Fireball and Fire Blast",
      spentWith = "Pyroblast",
      resource = "Kindling, up to 10",
      core = "Fireball and Fire Blast build Kindling (10 at most): a Fireball hit gives 2 (a critical one 3), a " ..
          "Fire Blast hit 3. Fire Blast holds 2 charges, each back in 8 sec, one at a time, and a critical Fire " ..
          "Blast gives you Hot Streak: your next Pyroblast is instant. Pyroblast spends all your Kindling and " ..
          "deals 10% more for each (100% at 10). A Pyroblast at full Kindling calls the Phoenix: it dives from " ..
          "behind you onto your target for as much as the Pyroblast dealt. Combustion becomes Rise of the Phoenix " ..
          "(2 min), taught even without Combustion: for 12 sec you are the phoenix. Your Fire spells always " ..
          "strike critically (so every Fire Blast gives Hot Streak), your Kindling is full and never spent, Fire " ..
          "Blast recharges 4 times as fast, and every Pyroblast calls the Phoenix. As it ends, the Phoenix Wake: " ..
          "the Phoenix dives through the enemy you hurt most, and every enemy takes 50% of the Fire damage you " ..
          "dealt it in the window.",
      loop = "Fireball and Fire Blast to full Kindling, then Pyroblast for the Phoenix (instant on Hot Streak). " ..
          "Save Rise of the Phoenix for the moment that matters: Fire Blast, instant Pyroblast, again and again.",
      mods = {
        { name = "Searing Blast",
          text = "Fire Blast holds 4 charges instead of 2." },
        { name = "Ember Heart",
          text = "You hold up to 15 Kindling instead of 10 (150% more for a full Pyroblast)." },
        { name = "Firestarter",
          text = "Fireball and Fire Blast give twice the Kindling on an enemy above 80% health." },
        { name = "Lingering Heat",
          text = "Pyroblast spends only half your Kindling: the rest stays for the next." },
        { name = "Fuel the Fire",
          text = "A critical Fire Blast gives 3 Kindling more." },
        { name = "Twin Phoenix",
          text = "A second, smaller Phoenix dives a moment after the first, for half its damage." },
        { name = "Searing Talon",
          text = "The Phoenix sears its target for 8 sec: your Pyroblasts deal 25% more to it." },
        { name = "Pyromaniac",
          text = "Each Pyroblast gives you back a Fire Blast charge." },
        { name = "Blazing Talon",
          text = "The Phoenix's dive sets its target burning for 40% of the dive more over 6 sec." },
        { name = "Heat Wave",
          text = "A critical Pyroblast leaves you 5 Kindling (not in Rise of the Phoenix)." },
        { name = "Long Rise",
          text = "Rise of the Phoenix lasts 18 sec instead of 12." },
        { name = "Phoenix Fury",
          text = "The Phoenix Wake deals 75% of the damage you dealt in the window instead of 50%." },
        { name = "Reborn",
          text = "Each critical Pyroblast takes 10 sec off Rise of the Phoenix's cooldown." },
        { name = "Ashes to Ashes",
          text = "An enemy that falls in Rise of the Phoenix sends its Wake on to the nearest enemy at once, and " ..
              "the window lasts 4 sec longer (3 times at most)." },
        { name = "Cinder Storm",
          text = "In Rise of the Phoenix, each Pyroblast also strikes every other enemy within 8 yards of its " ..
              "target for 60% of its damage." },
      },
      builds = {
        { name = "The Inferno", mods = { "Ember Heart", "Twin Phoenix", "Reborn" },
          text = "Huge Pyroblasts, two birds each, and Rise of the Phoenix again and again." },
        { name = "The Pyre", mods = { "Ember Heart", "Searing Talon", "Cinder Storm" },
          text = "Seared targets and Pyroblasts that splash the whole pack in the window." },
        { name = "The Long Burn", mods = { "Lingering Heat", "Blazing Talon", "Long Rise" },
          text = "Kindling kept between Pyroblasts, burning dives, and an 18 sec window." },
      },
    },
    { id = 37,
      name = "Rune of Astral Horizon",
      role = "Ranged DPS (Mage, Arcane)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_AstralHorizon",
      keywords = "mage arcane barrage blast missiles astral charge charges cleave starburst arcane power " ..
          "stars ricochet field",
      slots = { "Charging", "Barrage", "Arcane Power" },
      builtFrom = "Arcane Blast (and Arcane Missiles)",
      spentWith = "Arcane Barrage",
      resource = "Astral Charge, up to 5",
      core = "Each Arcane Blast that hits gives you an Astral Charge, up to 5, and an Arcane Missiles channel you " ..
          "finish gives 1. Each charge shows as a small Star circling you; they fade 20 sec after the last one " ..
          "you gained. Arcane Barrage spends them all: it deals 25% more damage for each charge, and with at " ..
          "least one, it also deals 50% of its damage to every other enemy within 8 yards of its target. A " ..
          "Barrage that spends 5 leaves a Star on its target that follows it and bursts 2 sec later for 25% of " ..
          "the Barrage's damage to every enemy within 10 yards. While Arcane Power is up, Arcane Barrage counts " ..
          "as fully charged and spends nothing; the rune teaches you Arcane Power if you don't have it. Arcane " ..
          "Barrage gives 2% of your maximum mana back for each charge it spends.",
      loop = "Arcane Blast five times, then Arcane Barrage: a big hit, a cleave and a Starburst on the pack. " ..
          "In Arcane Power, every Barrage is a full one, so weave one in after each Blast.",
      mods = {
        { name = "Deep Charge",
          text = "You can hold up to 7 Astral Charges instead of 5." },
        { name = "Quick Start",
          text = "An Arcane Blast with no charges gives 2 instead of 1." },
        { name = "Overcharged Blast",
          text = "At full charges (or in Arcane Power), Arcane Blast deals 20% more damage." },
        { name = "Missile Charge",
          text = "A finished Arcane Missiles channel gives 2 charges instead of 1." },
        { name = "Steady Charge",
          text = "Your charges never fade while you are in combat." },
        { name = "Wide Barrage",
          text = "Arcane Barrage's cleave deals 75% of its damage instead of 50%, within 10 yards instead of 8." },
        { name = "Focused Barrage",
          text = "Arcane Barrage no longer cleaves, but deals 40% more for each charge instead of 25%." },
        { name = "Bigger Starburst",
          text = "The Starburst deals 40% of the Barrage's damage instead of 25%." },
        { name = "Ricochet",
          text = "For each charge it spends, Arcane Barrage also looses a Star Bolt at another enemy within 15 " ..
              "yards of its target for 25% of its damage." },
        { name = "Star Field",
          text = "Arcane Barrage's cleave leaves a Star Field on its target's ground for 6 sec: each second, " ..
              "every enemy within 8 yards takes 6% of the Barrage's damage." },
        { name = "Endless Power",
          text = "In Arcane Power, each Arcane Blast that hits resets Arcane Barrage's cooldown." },
        { name = "Afterglow",
          text = "When Arcane Power ends, you gain full Astral Charges." },
        { name = "Empowered Cleave",
          text = "In Arcane Power, Arcane Barrage's cleave deals 100% of its damage." },
        { name = "Recharged Power",
          text = "Each Arcane Barrage that spends 5 charges or more takes 5 sec off Arcane Power's cooldown." },
        { name = "Free Power",
          text = "In Arcane Power, Arcane Barrage costs no mana." },
      },
      builds = {
        { name = "The Meteor", mods = { "Overcharged Blast", "Focused Barrage", "Recharged Power" },
          text = "Hard Blasts at full charge, then one enormous single-target Barrage, and Arcane Power back " ..
              "sooner for it." },
        { name = "The Starfall", mods = { "Deep Charge", "Bigger Starburst", "Empowered Cleave" },
          text = "Seven charges into a Barrage that cleaves the pack and drops a full-strength Starburst on it." },
        { name = "The Barrage Storm", mods = { "Quick Start", "Ricochet", "Endless Power" },
          text = "In Arcane Power, a full Barrage after every Blast, each one bouncing Star Bolts through the pack." },
      },
    },
    { id = 38,
      name = "Rune of Guiding Light",
      role = "Healer (Priest)",
      roles = { "HEALER" },
      icon = "Ability_Rune_GuidingLight",
      keywords = "priest holy heal healer tank prayer of mending greater heal star shield glow trail desperate " ..
          "farewell starburst",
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
          "bearer within 40 yards of you. Greater Heal on the star's bearer heals 15% more.",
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
        { name = "Desperate Light",
          text = "Star heals on a bearer below 35% health heal 40% more." },
        { name = "Lingering Light",
          text = "Each star heal also leaves a glow on its bearer that heals 20% of it over 4 sec. The next star " ..
              "heal refreshes the glow rather than stacking." },
        { name = "Rising Star",
          text = "The star's growth goes up to 60% instead of 30% (six heals in a row)." },
        { name = "Quickened Light",
          text = "Greater Heal on the star's current bearer makes the star heal them at once, without delaying " ..
              "its next regular heal. Once every 4 sec." },
        { name = "Seeking Light",
          text = "Every third star heal also heals the most injured ally within 15 yards of the bearer for the same " ..
              "amount. If the bearer dies, the star moves to that ally instead of fading." },
        { name = "Trail of Light",
          text = "When Greater Heal moves the star, it streaks to the new bearer and heals up to 3 injured allies " ..
              "within 10 yards of the old bearer for 50% of a star heal." },
        { name = "Steady Passage",
          text = "Moving the star keeps its growth instead of starting it over, and the move's shield is 25% " ..
              "stronger." },
        { name = "Final Benediction",
          text = "When the star's 12 sec run out, it heals its bearer at once for 2.5 star heals, at their grown " ..
              "size." },
        { name = "Afterglow",
          text = "When the star's 12 sec run out, it leaves Afterglow on its bearer: 3.25 star heals, at their " ..
              "grown size, spread over 8 sec." },
        { name = "Parting Grace",
          text = "When the star's 12 sec run out, it shields its bearer for 2.5 star heals, at their grown size, " ..
              "for 6 sec, and they move 30% faster for 3 sec." },
        { name = "Starburst Farewell",
          text = "When the star's 12 sec run out, it bursts: it heals its bearer and every injured ally within 10 " ..
              "yards of them for 1 star heal each, at its grown size." },
        { name = "Greater Farewell",
          text = "When the star's 12 sec run out, it heals its bearer for 1.5 star heals, at their grown size, and " ..
              "your next Greater Heal within 8 sec is instant and heals 30% more." },
      },
      builds = {
        { name = "The Beacon", mods = { "Steady Light", "Rising Star", "Final Benediction" },
          text = "Keep one ally under a star that grows twice as far and ends with a big heal." },
        { name = "The Guardian", mods = { "Shared Light", "Trail of Light", "Afterglow" },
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
      keywords = "druid balance moonkin starfire owl moon lunar arcane prey sentinel",
      slots = { "Guardian", "Descent", "Blessing" },
      builtFrom = "Starfire",
      spentWith = "The owls dive on their own",
      resource = "Lunar owls, up to 3 waiting",
      core = "Each Starfire that hits calls a lunar owl. 1 sec later it dives on the same enemy for 50% of that " ..
          "Starfire's damage, strikes every other enemy within 6 yards for 12% of that, and marks its target " ..
          "with Moonlit Prey for 8 sec. Up to 3 owls can wait to dive at once; one whose target dies fades. " ..
          "Starfire hitting an enemy with Moonlit Prey also calls the owl back through it: this return strike " ..
          "deals 30% of your Arcane spell power and uses up the Prey (the new owl lays fresh Prey when it dives). " ..
          "Opener: after 3 sec out of combat, your first Starfire of the next pull calls 3 owls at once. An " ..
          "opener not used in the first 15 sec of the pull is lost.",
      loop = "Starfire to send owls diving; Starfire the enemies they mark again to call them back.",
      mods = {
        { name = "Moonpiercer",
          text = "Owls deal 20% more to the enemy they dive on: 60% of the Starfire's damage. Their hits on nearby " ..
              "enemies are unchanged." },
        { name = "Silver Wings",
          text = "Each dive strikes the other enemies within 6 yards for 16% of its damage instead of 12%." },
        { name = "Lunar Flock",
          text = "Each owl strikes 3 times, 1 sec apart, for 40% of its damage each (120% in all). Every strike " ..
              "hits nearby enemies; only the first lays Moonlit Prey. The last makes your next Starfire within 5 " ..
              "sec cost 20% less mana." },
        { name = "Elder Sentinel",
          text = "Every fourth Starfire calls a Sentinel instead of an owl: it strikes that enemy at once, after 3 " ..
              "sec and after 6 sec, each for 45% of an owl's damage, following it." },
        { name = "Watchful Owl",
          text = "An owl whose target dies before it dives does not fade: it dives on the nearest enemy within 10 " ..
              "yards instead, 20% harder." },
        { name = "Swift Judgment",
          text = "Owls dive 0.1 sec after Starfire instead of 1 sec. Each owl makes your next Starfire within 5 sec " ..
              "cast 10% faster." },
        { name = "Patient Vigil",
          text = "Owls wait 3 sec instead of 1, then dive for 20% more damage." },
        { name = "Gathering Flight",
          text = "Your owls hold until 3 are waiting, or 4 sec after the first, then dive together, each 20% " ..
              "harder." },
        { name = "Talons of Night",
          text = "An owl's dive deals 40% more to an enemy below 35% health." },
        { name = "Sun and Moon",
          text = "The return strike also deals 15% of your Nature spell power to every other enemy within 6 " ..
              "yards." },
        { name = "Lunar Wound",
          text = "Each owl strike wounds its target for 60% of that strike again over 6 sec. A new wound adds to " ..
              "what is left of the last." },
        { name = "Guiding Wings",
          text = "Every third owl makes your next Starfire within 5 sec instant, and you move 20% faster for 5 sec." },
        { name = "Twin Moons",
          text = "The return strike also calls an owl that dives on that enemy for 35% of the Starfire's damage, " ..
              "and makes your next Starfire on it within 5 sec deal 15% more." },
        { name = "Hunted by Moonlight",
          text = "Moonlit Prey also makes its enemy take 10% more damage from your Starfire and your owls until it " ..
              "is used up." },
        { name = "Elune's Chosen",
          text = "Every second owl dives twice: a second full dive 0.5 sec after the first." },
      },
      builds = {
        { name = "The Hunter", mods = { "Moonpiercer", "Swift Judgment", "Lunar Wound" },
          text = "Owls that dive almost at once, hit their target harder, and leave a wound." },
        { name = "The Flock", mods = { "Silver Wings", "Patient Vigil", "Guiding Wings" },
          text = "Owls that wait, then hit whole packs, while your Starfire turns instant on the move." },
        { name = "The Watcher", mods = { "Lunar Flock", "Sun and Moon", "Twin Moons" },
          text = "Owls that strike three times, and a return strike that calls more owls and hits harder." },
      },
    },
    { id = 40,
      name = "Rune of Astral Convergence",
      role = "Ranged DPS (Druid, Balance)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_AstralConvergence",
      keywords = "druid balance moonkin wrath starfire sun moon eclipse sunlight moonlight splash aftershock " ..
          "shards scorch",
      slots = { "Collision", "Alignment", "Flare" },
      builtFrom = "Wrath",
      spentWith = "Starfire, then Wrath",
      resource = "Sunlight and Moonlight, 5 enemies",
      core = "Wrath leaves Sunlight on its target for 18 sec. Your Starfire on an enemy with Sunlight turns it into " ..
          "a collision: 100% of your Arcane spell power to that enemy and 90% of that to every other enemy " ..
          "within 8 yards. It then leaves Moonlight on the target for 18 sec. Your Wrath on an enemy with Moonlight " ..
          "flares: 40% of your Nature spell power to it and 75% of that to every other enemy within 8 yards, " ..
          "then leaves fresh Sunlight, so the cycle starts again. Up to 5 enemies can carry your Sunlight or " ..
          "Moonlight at once (the oldest loses it). A collision with no other enemy within 8 yards of its target " ..
          "deals 30% more to that target, so the cycle still pays off on a lone enemy. " ..
          "Opener: after 3 sec out of combat, your first Starfire of the next pull on an enemy without " ..
          "Sunlight still makes a Lunar Collision. An opener not used in the first 15 sec of the pull is " ..
          "lost.",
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
        { name = "Starfall Shards",
          text = "A collision that crits also fires 3 shards at random enemies within 12 yards, each for 20% of " ..
              "the collision's damage." },
        { name = "Lunar Aftershock",
          text = "2 sec after a collision, an aftershock hits every enemy within 8 yards of its target for 30% " ..
              "of the collision's damage." },
        { name = "Long Twilight",
          text = "Sunlight and Moonlight last 22 sec instead of 18. Each full second Sunlight was on an enemy adds " ..
              "5% to the collision on it, up to 25%." },
        { name = "Crossed Horizons",
          text = "The collision leaves Moonlight for 6 sec on the nearby enemies it hits that carry no mark. Your " ..
              "flare's hit on a nearby enemy with Moonlight deals 80% more and uses up that Moonlight." },
        { name = "Steady Orbit",
          text = "Each flare makes your next Wrath or Starfire within 5 sec cast 40% faster." },
        { name = "Dawn Chorus",
          text = "When Wrath leaves Sunlight, it also lays Sunlight for 9 sec on the nearest unmarked enemy " ..
              "within 8 yards, once every 6 sec. It still counts toward the 5-mark cap." },
        { name = "Shared Light",
          text = "When an enemy with your Sunlight or Moonlight dies, its mark jumps, with the time it had left, " ..
              "to the nearest unmarked enemy within 10 yards." },
        { name = "Solar Return",
          text = "The flare deals 80% more: 72% of your Nature spell power." },
        { name = "Lunar Dominance",
          text = "Each flare makes your next Starfire within 5 sec cast 50% faster and cost 20% less mana." },
        { name = "Eventide",
          text = "Each flare leaves a field for 4 sec: each second, every enemy within 6 yards of it takes 12% " ..
              "of your Arcane spell power. Up to 4 fields can be out at once." },
        { name = "Solar Scorch",
          text = "Each flare scorches its target for 50% of the flare's damage as Nature damage over 6 sec. A new " ..
              "scorch adds to what is left of the last." },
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
        { name = "The Wildfire", mods = { "Astral Rupture", "Shared Light", "Solar Scorch" },
          text = "Collisions and flares that burn over time while your marks jump from the fallen to the pack." },
      },
    },
    { id = 41,
      name = "Rune of Ursoc's Champion",
      role = "Tank (Druid, Guardian)",
      roles = { "TANK" },
      icon = "Ability_Rune_UrsocsChampion",
      keywords = "druid guardian bear tank barkskin maul shield absorb ursoc mark swing impact bleed quake",
      slots = { "Impact", "Guard", "Resolve" },
      builtFrom = "Barkskin, in Bear Form",
      spentWith = "Maul",
      resource = "Ursoc's Guard, 16 sec",
      core = "Barkskin cast in Bear Form also raises Ursoc's Guard for 16 sec: a shield that absorbs damage worth " ..
          "48% of your maximum health. That Barkskin comes back 30 sec sooner, and each main-hand swing in Bear " ..
          "Form (Maul included) brings it back 3 sec sooner. Each main-hand swing during the guard (Maul included) " ..
          "adds 1.5% of your maximum health to it, up to 9% per guard. Maul during the guard releases the impact, " ..
          "once per guard: every enemy in a 10-yard cone in front of you takes 75% of your attack power plus all " ..
          "the damage the guard has absorbed so far (that part at most 40% of your maximum health). The guard stays " ..
          "up afterwards until it is used up or runs out; leaving Bear Form ends it. The impact leaves Ursoc's Mark " ..
          "on every enemy it strikes for 6 sec: each deals you 5% less damage, and your Maul on a marked enemy also " ..
          "deals 20% of your attack power, with extra threat, to every enemy within 8 yards of it.",
      loop = "Barkskin in Bear Form, swing while the guard soaks and grows, then Maul for the impact and Maul the " ..
          "marked.",
      mods = {
        { name = "Crushing Champion",
          text = "The impact deals 30% more damage." },
        { name = "Packbreaker",
          text = "The impact deals 10% more for each enemy it strikes past the first (50% more at most)." },
        { name = "Unbroken Champion",
          text = "Maul no longer releases the impact. It comes on its own when the guard is used up or runs out, " ..
              "deals 25% more, and counts everything the guard absorbed." },
        { name = "Heavy Paws",
          text = "Each main-hand swing during the guard (Maul included) makes the impact deal 4% more, up to 24%." },
        { name = "Ursine Quake",
          text = "The impact leaves the ground shaking in its cone for 4 sec: each second, enemies there take 10% " ..
              "of your attack power and are slowed by 30%." },
        { name = "Rolling Guard",
          text = "Main-hand swings during the guard add 3% of your maximum health to it instead of 1.5%, up to 27% " ..
              "per guard." },
        { name = "Earthen Hide",
          text = "The guard absorbs 20% more when raised: 57.6% of your maximum health." },
        { name = "Ursoc's Challenge",
          text = "An enemy with Ursoc's Mark deals you 11% less damage instead of 5%." },
        { name = "Rending Maul",
          text = "The impact makes each enemy it hits bleed for 30% of the impact's damage over 6 sec. Maul on a " ..
              "bleeding enemy refreshes its bleed." },
        { name = "Bark Mantle",
          text = "The first time a guard is used up before it runs out, it reforms at 12% of your maximum health " ..
              "for 6 sec." },
        { name = "Defiant Roar",
          text = "The impact causes 50% more threat." },
        { name = "Restoring Force",
          text = "The impact heals you for 30% of the damage the impact deals, up to 9% of your maximum health." },
        { name = "Bear's Momentum",
          text = "After the impact, your next Maul within 6 sec deals 20% more damage." },
        { name = "Hibernating Heart",
          text = "When the guard ends, you heal for 30% of everything it absorbed over 6 sec, up to 18% of your " ..
              "maximum health." },
        { name = "Rooted Stance",
          text = "While the guard is up, standing still for 2 sec makes you take 8% less damage until you move or " ..
              "the guard ends." },
      },
      builds = {
        { name = "The Bulwark", mods = { "Packbreaker", "Earthen Hide", "Defiant Roar" },
          text = "Hold a whole pack: a bigger guard, and an impact that hits harder the more it hits and grabs " ..
              "their attention." },
        { name = "The Breaker", mods = { "Crushing Champion", "Rolling Guard", "Bear's Momentum" },
          text = "Grow the guard with every swing, then hit hard with the impact and the Maul after it." },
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
          "rapid fire arcane shot powder ricochet execute riposte dodge parry",
      slots = { "Pistol", "Powder", "Footwork" },
      builtFrom = "Sabre Slash (Sinister Strike)",
      spentWith = "Pistol Shot (Arcane Shot) and Broadside (Rapid Fire)",
      resource = "Opening Shot, one held",
      core = "While this rune is bound, Sinister Strike becomes Sabre Slash (same damage and combo point), Arcane " ..
          "Shot becomes Pistol Shot and Rapid Fire becomes Broadside; you get each only if you know the ability it " ..
          "replaces. Every third Sabre Slash that hits readies Opening Shot for 8 sec (you can hold only one). " ..
          "Pistol Shot needs Opening Shot: 10 Energy, 6 sec cooldown, an enemy within 20 yards, 110% of your attack " ..
          "power as Physical damage and 1 combo point. After a Pistol Shot, your next Sabre Slash within 6 sec " ..
          "deals 15% more and also hits one other enemy within 5 yards for 40% of its damage. Broadside is a " ..
          "finishing move (35 Energy, 12 sec cooldown): three blasts, each dealing 45% of your attack power plus 7% " ..
          "per combo point as Fire damage to its target and every other enemy within 8 yards. Broadside while " ..
          "Opening Shot is ready makes your next Pistol Shot deal 10% more per combo point spent (up to 50%). " ..
          "Broadside loads powder: your next Pistol Shot within 8 sec explodes for 35% of your attack power as Fire " ..
          "damage on every enemy within 8 yards of its target.",
      loop = "Sabre Slash until Opening Shot is ready, Broadside to load the powder, then Pistol Shot.",
      mods = {
        { name = "Heavy Caliber",
          text = "Pistol Shot deals 40% more damage." },
        { name = "Gunslinger",
          text = "Pistol Shot fires twice, 0.25 sec apart, each for 65% of its damage; it still grants only 1 combo " ..
              "point." },
        { name = "Scattershot",
          text = "Pistol Shot spreads in a cone: every other enemy in front of you, as far as 10 yards past its " ..
              "target, take half its damage." },
        { name = "Flame Pistol",
          text = "The powder explosion Broadside loads deals 60% more." },
        { name = "Ricochet",
          text = "A Pistol Shot that crits ricochets to one other enemy within 10 yards for 60% of its damage." },
        { name = "Powder and Steel",
          text = "The Sabre Slash after a Pistol Shot deals 30% more instead of 15%." },
        { name = "Between the Eyes",
          text = "Broadside while Opening Shot is ready makes your next Pistol Shot deal 15% more per combo point " ..
              "instead of 10% (up to 75%)." },
        { name = "Loaded Powder",
          text = "Broadside loads 2 powder explosions instead of 1, and they wait 16 sec instead of 8: each of your " ..
              "next 2 Pistol Shots explodes." },
        { name = "Coup de Grâce",
          text = "Pistol Shot on an enemy below 35% health deals 40% more and makes your next Sabre Slash within 6 " ..
              "sec deal 15% more." },
        { name = "Fourth Blast",
          text = "Broadside spent with 5 combo points fires a fourth blast." },
        { name = "Quick Draw",
          text = "Every second Sabre Slash that hits readies Opening Shot, instead of every third." },
        { name = "Cut and Run",
          text = "Pistol Shot makes you move 25% faster for 4 sec." },
        { name = "Efficient Duelist",
          text = "Pistol Shot gives back its 10 Energy, once every 6 sec." },
        { name = "Riposte Draw",
          text = "After you dodge or parry, your next Pistol Shot within 6 sec needs no Opening Shot and heals you " ..
              "for 4% of your maximum health. Once every 10 sec." },
        { name = "Arcane Powder",
          text = "Pistol Shot makes your next Pistol Shot within 12 sec deal 25% more damage." },
      },
      builds = {
        { name = "The Gunslinger", mods = { "Gunslinger", "Powder and Steel", "Quick Draw" },
          text = "Ready Pistol Shot every other Sabre Slash, fire it twice, and follow with a stronger slash." },
        { name = "The Executioner", mods = { "Heavy Caliber", "Between the Eyes", "Efficient Duelist" },
          text = "Broadside to load one huge Pistol Shot, and get its Energy back." },
        { name = "The Scatterer", mods = { "Scattershot", "Loaded Powder", "Cut and Run" },
          text = "Pistol Shots that spray the pack and explode after a Broadside, then speed you away." },
      },
    },
    { id = 43,
      name = "Rune of the Stormreaver",
      role = "Melee DPS (Shaman, Enhancement)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_Stormreaver",
      keywords = "shaman enhancement stormstrike lava lash storm thunder nature melee discharge magma surge " ..
          "windfury thunderhead thunderbomb magma breaker reset",
      slots = { "Stormstrike", "Lava Lash", "Storm" },
      builtFrom = "Stormstrike (and your swings)",
      spentWith = "Lava Lash",
      resource = "Molten Charge, 8 sec; resets",
      core = "Stormbringer: each of your melee swings that hits (Windfury's included) has a 20% chance to finish " ..
          "Stormstrike's cooldown and make your next Stormstrike within 10 sec cost no mana. Molten Charge: " ..
          "Stormstrike makes your next Lava Lash within 8 sec deal 40% more. Magma Surge: each of your melee swings " ..
          "that hits an enemy you hit with Stormstrike in the last 8 sec has a 10% chance to finish Lava Lash's " ..
          "cooldown (at most once every 1.5 sec). Eruption: Lava Lash on an enemy you hit with Stormstrike in the " ..
          "last 8 sec deals 55% of your attack power as Nature damage to every enemy within 8 yards of it. " ..
          "Discharge: Stormstrike charges you for 10 sec; meanwhile your melee abilities also strike their target " ..
          "with a discharge, once a second, for 25% of your attack power plus a third of your Nature spell power " ..
          "as Nature damage.",
      loop = "Stormstrike, then Lava Lash the same enemy; your swings keep resetting both.",
      mods = {
        { name = "Thunderbomb",
          text = "Stormstrike becomes Thunderbomb: you throw a bomb at an enemy up to 20 yards away that bursts 1 " ..
              "sec later for 65% of your weapon damage as Nature damage to every enemy within 8 yards. Each " ..
              "enemy hit counts as hit by Stormstrike, and Stormbringer resets it." },
        { name = "Static Strikes",
          text = "Stormstrike unleashes 3 discharges on its target at once, outside the once-a-second limit." },
        { name = "Eye of the Tempest",
          text = "Stormstrike deals 100% more damage when no other enemy is within 8 yards of its target." },
        { name = "Echoing Strike",
          text = "Stormstrike strikes its target twice more, 1 sec apart, each for 40% of its damage as Nature " ..
              "damage." },
        { name = "Overcharge",
          text = "Stormbringer's chance is 45% instead of 20%." },
        { name = "Magma Breaker",
          text = "Lava Lash becomes Magma Breaker: 35% of your weapon damage as Fire damage to every enemy in a " ..
              "10-yard cone in front of you. Molten Charge and Eruption apply to every enemy it hits that you hit " ..
              "with Stormstrike in the last 8 sec." },
        { name = "Molten Brand",
          text = "Eruption brands every enemy it hits as hit by Stormstrike for 8 sec, so your next Lava Lash on " ..
              "any of them erupts again." },
        { name = "White-Hot",
          text = "Lava Lash burns its target for 40% of your attack power as Fire damage over 6 sec, and each other " ..
              "enemy its Eruption hits for a quarter of that. A new burn adds to what is left of the last." },
        { name = "Hot Hand",
          text = "Magma Surge's chance is 20% instead of 10%, and a Lava Lash reset this way deals 60% more." },
        { name = "Cinder Echo",
          text = "Lava Lash deals your last Stormstrike's damage again as Fire damage to its target, and 40% of " ..
              "that to each other enemy its Eruption hits." },
        { name = "Stormfront",
          text = "Stormstrike and Lava Lash raise a storm around you for 16 sec: every 2 sec it deals 8% of your " ..
              "attack power as Nature damage to every enemy within 8 yards." },
        { name = "Tempo",
          text = "Each time you follow Stormstrike with Lava Lash, or Lava Lash with Stormstrike, you gain a stack " ..
              "of Tempo for 10 sec: 4% more damage each, up to 5 stacks." },
        { name = "Ride the Lightning",
          text = "Each time Stormbringer or Magma Surge resets Stormstrike or Lava Lash, your melee attack speed " ..
              "rises by 40% for 6 sec." },
        { name = "Thunderhead",
          text = "Each time Stormbringer or Magma Surge resets Stormstrike or Lava Lash, you gain a Thunderhead. " ..
              "At 3, your next Stormstrike or Lava Lash also blasts every enemy within 8 yards for 60% of your " ..
              "attack power as Nature damage." },
        { name = "Violent Grounding",
          text = "Each discharge also strikes every other enemy within 8 yards of its target for half its " ..
              "damage." },
      },
      builds = {
        { name = "The Bombardier", mods = { "Thunderbomb", "Magma Breaker", "Stormfront" },
          text = "Throw bombs and sweep cones of fire across the pack under a constant storm." },
        { name = "The Duelist", mods = { "Eye of the Tempest", "Cinder Echo", "Tempo" },
          text = "Double-damage Stormstrikes on a lone enemy, echoed by Lava Lash, with stacking damage." },
        { name = "The Thunderhead", mods = { "Overcharge", "Hot Hand", "Thunderhead" },
          text = "Reset Stormstrike and Lava Lash as often as possible and turn the resets into thunder blasts." },
      },
    },
    { id = 44,
      name = "Rune of Ember's Wrath",
      role = "Melee DPS (Druid, Feral)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_EmbersWrath",
      keywords = "druid feral cat form fire blast rake rip swipe cinder wound burn bleed fire mage energy claw " ..
          "blazing strike fiery explosion kindled flashpoint cauterize heal spread",
      slots = { "Ignition", "Claws", "Instinct" },
      builtFrom = "Rake or Rip",
      spentWith = "Fire Blast, in Cat Form too",
      resource = "Cinder Wound, 6 sec",
      core = "Fire Blast works in Cat Form, at its own mana cost and cooldown. Cast on an enemy bleeding from your " ..
          "own Rake, Rip or Blazing Bleed, it ignites Cinder Wound: 70% of your attack power plus 100% of your " ..
          "spell power as Fire damage over 6 sec, dealt every 2 sec. The bleed stays. A new Cinder Wound keeps what " ..
          "the old one had left, up to twice a fresh one. Rake or Rip on an enemy with your Cinder Wound adds 25% " ..
          "of your attack power as Fire damage at once, once every 6 sec for each enemy. Rip on it makes the wound " ..
          "last 1 sec longer for each combo point (up to 5 sec more for each wound). Fire Blast on an enemy that " ..
          "already has your Cinder Wound copies what is left of the wound to one more enemy within 8 yards that has " ..
          "none, once every 8 sec. Igniting a Cinder Wound readies your next Claw or Swipe within 10 sec. Claw " ..
          "becomes Blazing Strike: its hit lands again on a second enemy within 5 yards, and both take " ..
          "Blazing Bleed, 60% of your attack power over 6 sec. Swipe becomes Fiery Explosion: 55% of your attack " ..
          "power as Fire damage to every enemy within 8 yards, each left with a fresh Cinder Wound.",
      loop = "Rake or Rip, Fire Blast to ignite Cinder Wound, Rake and Rip to feed it; then the kindled Claw or " ..
          "Swipe.",
      spells = {
        ["Fire Blast"] = "Usable in Cat Form. On an enemy bleeding from your own Rake or Rip, ignites Cinder " ..
            "Wound: 70% of your attack power plus 100% of your spell power as Fire damage over 6 sec, and kindles " ..
            "your next Claw or Swipe within 10 sec.",
        ["Claw"] = "Kindled (after igniting a Cinder Wound): becomes Blazing Strike, its hit again on a second " ..
            "enemy within 5 yards, and both bleed for 60% of your attack power over 6 sec. Fire Blast ignites " ..
            "that bleed too.",
        ["Swipe (Cat)"] = "Kindled (after igniting a Cinder Wound): becomes Fiery Explosion, 55% of your attack " ..
            "power as Fire damage to every enemy within 8 yards, each left with a whole Cinder Wound.",
        ["Rake"] = "Your bleed lets Fire Blast ignite Cinder Wound on this enemy. On the wound, adds 25% of your " ..
            "attack power as Fire damage, once every 6 sec.",
        ["Rip"] = "Your bleed lets Fire Blast ignite Cinder Wound on this enemy. On the wound, adds 25% of your " ..
            "attack power as Fire damage (once every 6 sec) and makes it last 1 sec longer for each combo point.",
      },
      mods = {
        { name = "Cinderclaw",
          text = "Cinder Wound deals 30% more damage." },
        { name = "Wildfire Claws",
          text = "Blazing Strike hits every other enemy within 5 yards for half its damage, instead of one for " ..
              "its full damage. With no other enemy that close, its target takes 25% more." },
        { name = "Living Flame",
          text = "Cinder Wound deals 15% more damage." },
        { name = "Kindled Claws",
          text = "Blazing Strike on your Cinder Wound target makes the wound last 2 sec longer (up to 6 sec more " ..
              "for each wound)." },
        { name = "Flashpoint",
          text = "A Fire Blast that crits ignites a Cinder Wound 50% stronger." },
        { name = "Ember Rush",
          text = "Fire Blast makes you move 20% faster for 4 sec, and your next Blazing Strike or Fiery Explosion " ..
              "within 6 sec gives you 10 Energy back." },
        { name = "Smoldering Rake",
          text = "Rake on your Cinder Wound also deals the wound's next 2-sec hit at once. The wound loses that " ..
              "hit, so it deals the same damage, sooner." },
        { name = "Firestorm Pounce",
          text = "Fire Blast's wound copy reaches every enemy within 8 yards that has none, instead of one." },
        { name = "Searing Rend",
          text = "Fiery Explosion also leaves Blazing Bleed on every enemy it hits." },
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
        { name = "Cauterize",
          text = "Each hit of your Cinder Wound heals you for 15% of its damage, up to 2% of your maximum health " ..
              "per hit." },
        { name = "Burning Rake",
          text = "Rake on your Cinder Wound target makes your next Blazing Strike within 6 sec deal 30% more " ..
              "damage, as extra Fire damage." },
      },
      builds = {
        { name = "The Pyre", mods = { "Cinderclaw", "Smoldering Rake", "Phoenix Scar" },
          text = "One enemy with a stronger Cinder Wound that Rake burns faster and that bursts when it ends." },
        { name = "The Wildfire", mods = { "Wildfire Claws", "Firestorm Pounce", "Flame-Tipped Claws" },
          text = "Fire Blast spreads the wound through the pack, then Blazing Strikes hit several enemies, harder." },
        { name = "The Ember", mods = { "Living Flame", "Ember Rush", "Ashen Renewal" },
          text = "Fire Blast and the kindled strikes keep your Energy up and your feet fast." },
      },
    },
    { id = 45,
      name = "Rune of Whitefang",
      role = "Melee DPS (Druid, Feral)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_Whitefang",
      keywords = "druid feral cat form icy touch shred mangle frost frozen prey shatter death knight energy claw " ..
          "frostfang glacial burst frozen wound frost fever swipe heal",
      slots = { "Shatter", "Hunt", "Instinct" },
      builtFrom = "Icy Touch, in Cat Form too",
      spentWith = "Shred or Mangle",
      resource = "Frozen Prey, 16 sec",
      core = "Icy Touch, in Cat Form or not (its Frost rune, damage and Frost Fever as usual), lays Frozen Prey on " ..
          "its enemy for 16 sec. Your next Shred or Mangle on that enemy shatters it for 200% of your attack power " ..
          "as Frost damage. Only one enemy carries your Frozen Prey at a time, and each shatter uses it up. A " ..
          "shatter from Mangle also leaves Frozen Wound: 25% of your attack power as Frost damage over 6 sec, " ..
          "dealt every second (Shred hits harder up front; Mangle leaves the wound). Shred on your Frozen Wound " ..
          "deals its next second of damage at once. A second Icy Touch on your Frozen Prey makes its shatter deal " ..
          "15% more and the Frozen Prey last 2 sec longer, once for each Frozen Prey. Each shatter readies your " ..
          "next Claw within 10 sec: it becomes Frostfang Strike, its hit lands again on a second enemy within 5 " ..
          "yards, and both take Frostbite, 100% of your attack power as Frost damage over 6 sec, and are slowed " ..
          "by 30% for 6 sec.",
      loop = "Icy Touch, then Mangle to shatter the Frozen Prey and leave Frozen Wound; Shred the wound, then the " ..
          "Frostfang Strike.",
      spells = {
        ["Icy Touch"] = "Usable in Cat Form. Lays Frozen Prey on the enemy for 16 sec; your next Shred or Mangle " ..
            "on it shatters it for 200% of your attack power as Frost damage. A second one on your Frozen Prey " ..
            "makes the shatter deal 15% more.",
        ["Claw"] = "Frostbitten (after a shatter): becomes Frostfang Strike, its hit again on a second enemy " ..
            "within 5 yards, and both frostbitten for 100% of your attack power over 6 sec and 30% slower.",
        ["Swipe (Cat)"] = "With Glacial Burst, frostbitten (after a shatter): becomes Glacial Burst, 100% of " ..
            "your attack power as Frost damage to every enemy within 8 yards, each slowed 50% for 4 sec.",
        ["Shred"] = "Shatters your Frozen Prey on this enemy for 200% of your attack power as Frost damage. On " ..
            "your Frozen Wound, deals its next second of damage at once.",
        ["Mangle (Cat)"] = "Shatters your Frozen Prey on this enemy for 200% of your attack power as Frost " ..
            "damage, and leaves Frozen Wound.",
      },
      mods = {
        { name = "Predator's Fang",
          text = "The shatter deals 15% more damage." },
        { name = "Killing Frost",
          text = "The shatter deals 45% more to an enemy below 35% health." },
        { name = "Glacial Claws",
          text = "The shatter also hits every other enemy within 8 yards of its target for 40% of its damage." },
        { name = "Brittle Bones",
          text = "A shatter uses up your Frost Fever on its enemy and deals all the damage it had left at once, " ..
              "plus 30%." },
        { name = "Winter's Echo",
          text = "3 sec after a shatter, a second shatter hits the same enemy for 30% of the first." },
        { name = "Frozen Wound",
          text = "Frozen Wound deals 100% more damage: 50% of your attack power over 6 sec." },
        { name = "Cold Blood",
          text = "Shred on your Frozen Wound also deals 20% of your attack power as Frost damage, once every 3 " ..
              "sec." },
        { name = "Stalking Chill",
          text = "Frozen Prey lasts 24 sec instead of 16, and each full 4 sec it stays on its enemy adds 5% to its " ..
              "shatter (up to 20%)." },
        { name = "Pack Prey",
          text = "When a shatter uses up Frozen Prey, the nearest other enemy within 8 yards gets Frozen Prey for " ..
              "8 sec, once every 12 sec." },
        { name = "Rime Trail",
          text = "A shatter spreads your Frost Fever, with the time it has left, to every enemy within 8 yards " ..
              "that lacks it." },
        { name = "Glacial Burst",
          text = "A shatter also readies your next Swipe (whichever of Claw or Swipe comes first): it becomes " ..
              "Glacial Burst, 100% of your attack power as Frost damage to every enemy within 8 yards, each " ..
              "slowed by 50% for 4 sec. It does not shatter Frozen Prey." },
        { name = "Winter's Recovery",
          text = "Shattering Frozen Prey gives you 8 Energy, once every 9 sec." },
        { name = "Lingering Frost",
          text = "Shattering slows the enemy by 30% for 3 sec, and your next Shred within 10 sec deals 30% more " ..
              "damage." },
        { name = "Feast of Winter",
          text = "Shattering heals you for 30% of the shatter's damage, up to 6% of your maximum health, once " ..
              "every 10 sec." },
        { name = "Cold Pursuit",
          text = "Icy Touch makes you move 30% faster for 4 sec, and your next Shred or Mangle within 6 sec costs " ..
              "5 less Energy." },
      },
      builds = {
        { name = "The Fang", mods = { "Predator's Fang", "Frozen Wound", "Winter's Recovery" },
          text = "One enemy: a bigger shatter, a deadlier Frozen Wound, and Energy back." },
        { name = "The Pack", mods = { "Glacial Claws", "Pack Prey", "Glacial Burst" },
          text = "Each shatter hits the enemies around your target and marks the next, and Swipe freezes the pack." },
        { name = "The Stalker", mods = { "Brittle Bones", "Stalking Chill", "Feast of Winter" },
          text = "Let the Frozen Prey ripen, then shatter it with your Frost Fever for a big heal." },
      },
    },
    { id = 46,
      name = "Rune of Red Communion",
      role = "Tank (Death Knight, Blood; Warlock, Affliction)",
      roles = { "TANK" },
      icon = "Ability_Rune_RedCommunion",
      keywords = "death knight blood boil blood strike link tether crimson communion sanguine recall absorb shadow " ..
          "warlock affliction tank heal rage tithe chain bulwark burst",
      slots = { "Communion", "Reclamation", "Recall" },
      builtFrom = "Blood Boil (Crimson Communion)",
      spentWith = "Blood Strike and Sanguine Recall (Death Strike)",
      resource = "Crimson Links, 5 at once",
      core = "Blood Boil becomes Crimson Communion: 20 Rage instead of a Blood rune, a 6 sec cooldown. It links " ..
          "every enemy it hits to you for 10 sec. Blood Reclamation: in combat, 22.5% of all the damage " ..
          "you deal to linked enemies heals you, gathered and healed once a second (at most 9% of your maximum " ..
          "health each second). Blood Strike on a linked enemy also deals Crimson Strike to it, 55% of your attack " ..
          "power as Shadow damage, and, once every 2 sec, sends a Communion Pulse: 30% of your attack power as " ..
          "Shadow damage to every other linked enemy within 20 yards. Blood Strike on a linked enemy renews its " ..
          "link to the full duration, once every 2 sec. Death Strike becomes " ..
          "Sanguine Recall (18 sec cooldown, free, off the global cooldown; needs a linked enemy within 20 yards): " ..
          "each linked enemy in range takes 30% of your attack power as Shadow damage, and you get an absorb of 9% " ..
          "of your maximum health, plus 1.5% for each linked enemy past the first (15% at most), for 5 sec. NPC " ..
          "attacks never critically strike you, and your taunt (Taunt, Growl, Dark Command or Righteous Defense) " ..
          "becomes Challenge (free, 30 yards, 8 sec cooldown).",
      loop = "Crimson Communion to link the pack, Blood Strike a linked enemy, Sanguine Recall before a big hit.",
      spells = {
        ["Death Strike"] = "Becomes Sanguine Recall.",
        ["Blood Boil"] = "Crimson Communion: links every enemy it hits to you for 10 sec. Costs 20 Rage and " ..
            "has a 6 sec cooldown instead of its Blood rune.",
        ["Blood Strike"] = "On a linked enemy: Crimson Strike, 55% of your attack power as Shadow damage, and a " ..
            "pulse of 30% of your attack power as Shadow damage to the other links, once every 2 sec, " ..
            "and it renews that enemy's link to the full duration.",
      },
      mods = {
        { name = "Sovereign Bond",
          text = "Your selected enemy deals you 5% less damage while it is linked and within 20 yards of you." },
        { name = "Bloodbound Court",
          text = "The rune's own damage to linked enemies is 25% higher." },
        { name = "Long Veins",
          text = "Links last 15 sec instead of 10 and reach 30 yards instead of 20, and Crimson Strike deals 80% of " ..
              "your attack power instead of 55%." },
        { name = "Crimson Tithe",
          text = "Crimson Communion deals 25% of your attack power as Shadow damage to every enemy it links, and " ..
              "each enemy past the first gives you 3 Rage (12 at most)." },
        { name = "Blood Chain",
          text = "When a linked enemy dies, its link jumps, with the time it had left, to every unlinked enemy " ..
              "within 8 yards of it." },
        { name = "Crimson Feast",
          text = "Blood Reclamation heals you for 27% of the damage instead of 22.5%." },
        { name = "Arterial Echo",
          text = "Blood Strike on a linked enemy also deals 35% of your attack power as Shadow damage to it over 4 " ..
              "sec. A new one adds what the last had left, up to twice a fresh one." },
        { name = "Shared Weakness",
          text = "Enemies hit by your Communion Pulse deal you 8% less magic damage for 4 sec." },
        { name = "Overflowing Veins",
          text = "Blood Reclamation healing past your maximum health becomes an absorb for 6 sec, up to 6% of your " ..
              "maximum health." },
        { name = "Pulse Ward",
          text = "When Blood Strike sends a Communion Pulse, you get an absorb of 1% of your maximum health for " ..
              "each enemy it hits (4% at most) for 4 sec, once every 6 sec." },
        { name = "Coagulated Throne",
          text = "Sanguine Recall's absorb starts at 15% of your maximum health instead of 9%, up to 21% instead of " ..
              "15%." },
        { name = "Rapid Recall",
          text = "Sanguine Recall's cooldown is 14 sec instead of 18." },
        { name = "Blood for Blood",
          text = "Sanguine Recall deals 45% of your attack power to each link instead of 30%, and heals you for 6% " ..
              "of your maximum health." },
        { name = "Bloodburst",
          text = "When Sanguine Recall's absorb is used up, it bursts for 25% of your attack power as Shadow damage " ..
              "to every linked enemy within 20 yards." },
        { name = "Crimson Bulwark",
          text = "Sanguine Recall also makes each linked enemy it hits deal you 8% less damage for 6 sec." },
      },
      builds = {
        { name = "Boss Anchor", mods = { "Sovereign Bond", "Crimson Feast", "Coagulated Throne" },
          text = "Hold one big enemy: it hits you less, you heal more from it, and Recall absorbs more." },
        { name = "Distributed Suppression", mods = { "Bloodbound Court", "Shared Weakness", "Rapid Recall" },
          text = "Hit linked enemies harder, weaken their spells on you, and Recall more often." },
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
          "worldheart shield druid guardian tank place worldheart surge ripple echo heartstone emberline",
      slots = { "Shockcraft", "Worldheart", "Enhancement" },
      builtFrom = "Earth, Flame or Frost Shock",
      spentWith = "Stormstrike and Lava Lash (Magma Lash)",
      resource = "The Worldheart Totem's last command, 10 sec",
      core = "Stoneskin Totem becomes Worldheart Totem (6 sec cooldown): a totem that follows 4 yards behind you " ..
          "for 30 min. While it is out and you have a shield equipped, you have Worldguard: 8% less damage taken " ..
          "and 200% more threat. Each Earth, Flame or Frost Shock also gives the totem a command that acts around " ..
          "it. Earth Shock: you get an absorb of 9% of your maximum health for 4 sec. Flame Shock: every enemy " ..
          "within 8 yards of it takes 40% of your attack power as Fire damage. Frost Shock: a Frost hold on every " ..
          "enemies within 10 yards of it for 12 sec; they are slowed by 35% and deal you 6% less damage, plus 1% " ..
          "for each enemy held (12% at most). Stormstrike repeats your last command (if given within 10 sec) at 60% " ..
          "strength, once every 6 sec. Lava Lash, with the totem within 20 yards, lays a magma line from you to it " ..
          "for 4 sec: each second, every enemy on the line takes 20% of your attack power as Fire damage. " ..
          "Totemic Recall becomes Place Worldheart (8 sec cooldown): the totem jumps to your target within 20 yards " ..
          "(or to you) and stays there for 6 sec. NPC attacks never critically strike you, and your taunt becomes " ..
          "Challenge (free, 30 yards, 8 sec cooldown).",
      loop = "Worldheart Totem and a shield; Frost Shock to hold the pack, other Shocks between; Stormstrike to " ..
          "repeat.",
      spells = {
        ["Stoneskin Totem"] = "Becomes Worldheart Totem.",
        ["Totemic Recall"] = "Becomes Place Worldheart.",
        ["Earth Shock"] = "Commands the Worldheart: an absorb of 3% of your maximum health for 4 sec.",
        ["Flame Shock"] = "Commands the Worldheart: 40% of your attack power as Fire damage to every enemy " ..
            "within 8 yards of it.",
        ["Frost Shock"] = "Commands the Worldheart: every enemy within 10 yards of it slowed 35% and dealing " ..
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
        { name = "Rippling Commands",
          text = "A command of a different Shock than your last one, given within 6 sec of it, is 25% stronger." },
        { name = "Echoing Totem",
          text = "Place Worldheart repeats your last command (if given within 10 sec) at half strength where the " ..
              "totem lands, once every 8 sec." },
        { name = "Deepstone Heart",
          text = "Worldguard reduces damage taken by 11% instead of 8%. It still needs a shield equipped." },
        { name = "Wide Communion",
          text = "Your commands reach 12 yards from the totem, and the Frost " ..
              "hold grows by 1.6% for each enemy held instead of 1% (9.6% at most)." },
        { name = "Striding Heart",
          text = "Place Worldheart's cooldown is 5 sec instead of 8, and placing the totem makes you move 25% " ..
              "faster for 3 sec; meanwhile enemies in your Frost hold deal you 10% less." },
        { name = "Heartstone Ward",
          text = "Standing within 8 yards of your placed Worldheart while Worldguard is up gives you an absorb of " ..
              "6% of your maximum health for 4 sec, once every 8 sec." },
        { name = "Worldguard Surge",
          text = "Taking a hit worth more than 10% of your maximum health while Worldguard is up makes your next " ..
              "Shock's command within 6 sec 20% stronger, once every 8 sec." },
        { name = "Resonant Strikes",
          text = "Lava Lash also repeats your last command at 60% strength, and repeats from Stormstrike and Lava " ..
              "Lash can come once every 4 sec instead of 6." },
        { name = "Molten Causeway",
          text = "Magma Lash's line deals 30% of your attack power each second instead of 20% and is 5 yards wide " ..
              "instead of 3." },
        { name = "Stoneblood Lash",
          text = "Lava Lash heals you for 4.5% of your maximum health, once every 4 sec." },
        { name = "Totemic Surge",
          text = "Stormstrike with the totem within 8 yards of you repeats your last command at 80% strength " ..
              "instead of 60%." },
        { name = "Emberline Ward",
          text = "Each second your magma line hits at least one enemy, you get an absorb of 1.5% of your maximum " ..
              "health for 4 sec, added to what is left, up to 6%." },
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
          "intercession scar demon tank void shell ablative rebuke petition hollow",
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
          "cooldown): 15% less damage taken for 6 sec, and meanwhile Covenant Lash also hits every other enemy " ..
          "within 6 yards of its target for 50% of its damage. Covenant Lash scars its target for 8 sec: it deals " ..
          "you 6% less damage. NPC attacks never critically strike you.",
      loop = "Bind your Voidwalker; Covenant Lash for threat, Soul Siphon to heal; Dark Intercession before a big " ..
          "hit.",
      spells = {
        ["Shadow Ward"] = "Becomes Dark Intercession.",
        ["Summon Voidwalker"] = "Becomes Bind: Voidwalker: a Voidwalker binds to you as Covenant Armor.",
        ["Searing Pain"] = "While bound: Covenant Lash, an instant 10-yard lash for 80% of your spell power as " ..
            "Shadowflame damage with 100% more threat; it scars its target (6% less damage to you) for 8 sec.",
        ["Drain Life"] = "While bound: Soul Siphon, a 3 sec channel you can move in (70% speed): 45% of your " ..
            "spell power and 1.25% of your maximum health back each second; its victim Hollowed (16% less damage " ..
            "to you) for 15 sec.",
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
        { name = "Void Shell",
          text = "While bound, falling below 50% health gives you an absorb of 15% of your maximum health for 6 " ..
              "sec, once every 45 sec." },
        { name = "Ablative Void",
          text = "While bound, each melee hit you take adds 50 armor for 10 sec, up to 10 times, feeding armor past " ..
              "the cap." },
        { name = "Deep Extraction",
          text = "Soul Siphon heals you for 6.75% of your maximum health each second instead of 3.75%." },
        { name = "Siphoning Ward",
          text = "Each second of Soul Siphon also gives you an absorb of 3% of your maximum health for 3 sec, added " ..
              "to what is left of it, up to 9%." },
        { name = "Unfettered Drain",
          text = "Soul Siphon no longer slows you and reaches 30 yards instead of 20, and its target deals you 20% " ..
              "less instead of 16%." },
        { name = "Deepening Drain",
          text = "Each second of Soul Siphon deals 15% more than the last and heals 0.75% more of your maximum " ..
              "health than the last." },
        { name = "Hollow Hunger",
          text = "Covenant Lash on a Hollowed enemy takes 3 sec off Soul Siphon's cooldown and heals you for 1.5% " ..
              "of your maximum health, once every 3 sec." },
        { name = "Guardian Manifest",
          text = "Dark Intercession reduces damage taken by 22% instead of 15%." },
        { name = "Legion's Rebuke",
          text = "During Dark Intercession, Covenant Lash hits the other enemies within 6 yards for 75% of its " ..
              "damage instead of 50%." },
        { name = "Frequent Petition",
          text = "Dark Intercession's cooldown is 24 sec instead of 30, and it heals you for 6% of your maximum " ..
              "health." },
        { name = "Void Rebuke",
          text = "During Dark Intercession, each enemy that hits you in melee is lashed for 15% of your spell power " ..
              "as Shadowflame damage, with extra threat, once every 2 sec per enemy." },
        { name = "Petitioner's Lash",
          text = "Covenant Lash takes 1 sec off Dark Intercession's cooldown, once every 4 sec. During Dark " ..
              "Intercession it gives you an absorb of 2% of your maximum health for 4 sec instead." },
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
      keywords = "warlock affliction shadow bolt corruption rift lash damage over time execute seed of corruption " ..
          "aoe pack",
      slots = { "Maw", "Anchor", "Appetite" },
      builtFrom = "Shadow Bolt on your Corruption target, Seed of Corruption",
      spentWith = "The Rifts' lashes (automatic)",
      resource = "Up to 3 Rifts, 6 sec each",
      core = "A Shadow Bolt that hits your Corruption target opens a Hungering Rift on that enemy (its host) for 6 " ..
          "sec. Up to 3 Rifts can be open at once, each on a different enemy; a fourth closes the oldest. Every 2 " ..
          "sec each Rift lashes: its host takes 25% of your Shadow spell power as Shadow damage, and every other " ..
          "enemy with your Corruption within 8 yards of it takes 30% of that. A lash deals 5% more to an enemy for " ..
          "each of your damage over time effects on it (up to 5, so 25% more). A 6 sec Rift lashes 3 times. Shadow " ..
          "Bolt on a Rift's host renews the Rift and makes its next lash deal 20% more. Seed of Corruption's " ..
          "explosion opens or renews a Rift on the enemy you seeded, and puts your Corruption on every enemy it " ..
          "hits that lacks it. A Rift whose host is below 25% health lashes every 1.5 sec. " ..
          "Opener: after 3 sec out of combat, your first Shadow Bolt of the next pull opens a " ..
          "Rift on an enemy without one, even without your Corruption, and it lashes at once. An opener not " ..
          "used in the first 15 sec of the pull is lost.",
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
        { name = "Rending Maw",
          text = "A lash that crits also strikes the nearest enemy within 8 yards of its host that lacks your " ..
              "Corruption, for 30% of the host's damage, and puts your Corruption on it." },
        { name = "Starving Maw",
          text = "Lashes deal 50% more to a host below 35% health." },
        { name = "Lingering Rift",
          text = "Rifts last 8 sec instead of 6, so each lashes 4 times." },
        { name = "Open Wound",
          text = "A Rift stays where it opened and lashes its host only while the host is within 20 yards of that " ..
              "spot. Each lash in a row deals 15% more than the last (45% more at most)." },
        { name = "Fourth Mouth",
          text = "Up to 4 Rifts can be open at once instead of 3." },
        { name = "Corrupt Anchor",
          text = "Each lash makes your Corruption on every enemy it hits last 1 sec longer (up to 6 sec more for " ..
              "each Corruption)." },
        { name = "Seeded Ground",
          text = "A new Rift that Seed of Corruption opens lashes at once." },
        { name = "Lingering Torment",
          text = "Each lash also deals 50% of its damage again as Shadow damage over 6 sec to every enemy it hits." },
        { name = "Last Gasp",
          text = "Every third lash of a Rift erupts for 27% of your spell power on every enemy within 8 yards " ..
              "of its host. If the host dies before then, it erupts for half." },
        { name = "Endless Appetite",
          text = "Each lash makes its Rift last 1 sec longer (up to 4 sec more for each Rift). When the host dies, " ..
              "the Rift moves to another of your Corruption targets within 15 yards." },
        { name = "Glutton's Echo",
          text = "Every third lash of a Rift also deals 40% of your spell power as Shadow damage to each enemy it " ..
              "hits that carries your Corruption." },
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
      keywords = "death knight frost howling blast obliterate frost strike northwind gale storm icy touch frozen " ..
          "ground frost fever",
      slots = { "Gale", "Wind", "Sentence" },
      builtFrom = "Howling Blast (Northwind, Gale Force), Frost Strike and Icy Touch (Gale Force)",
      spentWith = "Obliterate on a marked enemy (every stack)",
      resource = "Gale Force, up to 5; Northwind on what Howling Blast hits, 18 sec",
      core = "Howling Blast marks each enemy it hits with Northwind for 18 sec, gives back the Unholy rune it " ..
          "spent, and gives you a stack of Gale Force (20 sec, up to 5) for each enemy it hits, up to 3. Every " ..
          "second, the Northwind gale deals 5.25% of your attack power as Frost damage to each marked enemy, 8% " ..
          "more for each stack of Gale Force. Frost Strike on a marked enemy gives 2 stacks and deals 15% of your " ..
          "attack power as Frost damage; Icy Touch on a marked enemy gives 2. Obliterate on a marked enemy passes " ..
          "the sentence: it spends all your Gale Force on the Howling Storm, 30% of your attack power as Frost " ..
          "damage for each stack (150% at 5) to every marked enemy. When a marked enemy dies, the ground where it " ..
          "fell freezes for 4 sec (one patch at a time): each second, every enemy within 6 yards of it takes 7.5% " ..
          "of your attack power as Frost damage. The gale and the storm grow with your Frost damage bonuses.",
      loop = "Howling Blast to mark the pack, Frost Strike to build Gale Force, Obliterate to spend it all on the " ..
          "storm.",
      mods = {
        { name = "Glacial Edge",
          text = "The gale deals 25% more damage." },
        { name = "Rimeblade",
          text = "Obliterate on a marked enemy also deals 30% of your attack power as Frost damage to it, and half " ..
              "that to every enemy in a line behind it." },
        { name = "Winter's Reach",
          text = "Frost Strike on a marked enemy gives 3 stacks of Gale Force instead of 2." },
        { name = "Eye of the Storm",
          text = "The Howling Storm deals 60% more damage." },
        { name = "Rime Shards",
          text = "Each second, the gale also hits one other enemy within 5 yards of each marked enemy for 30% of " ..
              "the gale's damage to it." },
        { name = "Sharpened Wind",
          text = "Icy Touch on a marked enemy gives 4 stacks of Gale Force instead of 2." },
        { name = "Frozen Ground",
          text = "The frozen ground a fallen marked enemy leaves deals 50% more damage, slows enemies by 25%, and " ..
              "marks every enemy it hits with Northwind." },
        { name = "Winter's Return",
          text = "Frost Strike's extra Frost damage on a marked enemy is 30% of your attack power instead of 15%." },
        { name = "Rallying Gust",
          text = "Howling Blast renews Northwind on every marked enemy, even ones it missed. If it hits 3 or more " ..
              "enemies, your next Frost Strike within 10 sec costs no runic power." },
        { name = "Deepening Cold",
          text = "Each second an enemy stays marked, the gale deals 4% more damage to it, up to 40%. Renewing the " ..
              "mark keeps the bonus." },
        { name = "Shattering Sentence",
          text = "Each enemy the Howling Storm hits shatters, dealing 25% of its storm damage to every other enemy " ..
              "within 8 yards. In a pack the shards chain from enemy to enemy." },
        { name = "Icy Wound",
          text = "The Howling Storm also deals 30% of its damage again to each enemy as Frost damage over 6 sec." },
        { name = "Cold Recovery",
          text = "After the Howling Storm you keep 2 stacks of Gale Force instead of none." },
        { name = "Relentless North",
          text = "The Howling Storm resets the cooldown of Howling Blast, and your next Howling Blast gives back " ..
              "both of its runes." },
        { name = "Winter's Herald",
          text = "After the Howling Storm, your next Howling Blast, Icy Touch or Frost Strike within 10 sec deals " ..
              "100% more damage and gives you 5 stacks of Gale Force." },
      },
      builds = {
        { name = "The Avalanche", mods = { "Winter's Reach", "Eye of the Storm", "Shattering Sentence" },
          text = "Frost Strike to 5, then one Obliterate that shatters through the whole pack." },
        { name = "The Endless Winter", mods = { "Rallying Gust", "Sharpened Wind", "Relentless North" },
          text = "Storm, Howling Blast again for free, storm again." },
        { name = "The Herald", mods = { "Rimeblade", "Winter's Return", "Winter's Herald" },
          text = "Every storm hands you a doubled Frost Strike and a full gale for the next one." },
      },
    },
    { id = 51,
      name = "Rune of Trueshot",
      role = "Ranged DPS (Hunter, Marksmanship)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_Trueshot",
      keywords = "hunter marksmanship aimed shot trueshot aim arrows volley rapid fire arcane shot exposed target " ..
          "steady shot splinter execute single target",
      slots = { "Shot", "Arrows", "Volley" },
      builtFrom = "Steady Shot and Arcane Shot (Aim, arrows); Aimed Shot (empowered arrows)",
      spentWith = "Trueshot (in Rapid Fire's place)",
      resource = "Aim, up to 5; arrows, up to 5",
      core = "Each Steady Shot and Arcane Shot that hits gives you 1 Aim (up to 5; it lasts 20 sec, and each new " ..
          "one renews it), and each Steady Shot takes 1 sec off Aimed Shot's cooldown. Arcane Shot loads 3 arrows " ..
          "and a critical Steady Shot 2. Aimed Shot uses up all your Aim and deals 15% more for each; as it lands " ..
          "it loads an arrow of that strength. You hold up to 5 arrows; once full, a stronger arrow replaces your " ..
          "weakest. Trueshot takes Rapid Fire's place: instant, with a 20 sec cooldown, it looses every " ..
          "loaded arrow at your target, 0.2 sec apart (with none loaded, one arrow). Each arrow deals 50% of your " ..
          "ranged weapon damage plus 35% of your ranged attack power, times its strength, as Physical damage (it " ..
          "can critically strike; armor reduces it). Trueshot leaves Exposed Target on its target for 6 sec: your " ..
          "next Arcane Shot on it deals 20% more and loads 1 more arrow. An Aimed Shot that uses 5 Aim charges " ..
          "your next Trueshot within 8 sec: it also deals 30% of your ranged attack power as Arcane damage.",
      loop = "Arcane Shot on cooldown and Steady Shot for Aim and arrows; Aimed Shot on cooldown for an empowered " ..
          "arrow; Trueshot when it is ready.",
      mods = {
        { name = "Steady Hand",
          text = "Each Aim makes your next Aimed Shot, and the arrow it loads, 25% stronger instead of 15%." },
        { name = "Focused Aim",
          text = "You can hold up to 8 Aim instead of 5." },
        { name = "Snap Shot",
          text = "The arrows Arcane Shot and Steady Shot load are as strong as your Aim would make an " ..
              "Aimed Shot, without spending it." },
        { name = "Rapid Reload",
          text = "Steady Shot takes 2 sec off Aimed Shot's cooldown instead of 1." },
        { name = "Overflowing Aim",
          text = "Each Aim you would gain past your limit loads an arrow of strength 1 instead, once every 2 sec." },
        { name = "Perfect Shot",
          text = "Trueshot's arrows deal 25% more." },
        { name = "Marked Weakness",
          text = "Exposed Target lasts for your next 2 Arcane Shots on that enemy, and each deals 60% more instead " ..
              "of 20%." },
        { name = "Arcane Arrow",
          text = "A charged Trueshot's extra Arcane damage is 110% of your ranged attack power instead of 30%." },
        { name = "Splintering Arrow",
          text = "Each Trueshot arrow that critically strikes splinters, dealing 30% of its damage to up to 2 other " ..
              "enemies within 8 yards of your target." },
        { name = "Full Quiver",
          text = "You can load up to 7 arrows instead of 5." },
        { name = "Deadeye",
          text = "Each arrow of a volley has 5% more critical strike chance than the one before it (the fifth 20% " ..
              "more)." },
        { name = "Executioner",
          text = "Trueshot's arrows deal 50% more to an enemy below 35% health." },
        { name = "Follow-Up Shot",
          text = "After Trueshot, your next Arcane Shot within 6 sec deals 35% more and gives 2 more Aim." },
        { name = "Steady Recovery",
          text = "After Trueshot, your next 2 Steady Shots within 15 sec cast 50% faster, and each takes 2 sec off " ..
              "Aimed Shot's cooldown." },
        { name = "Quick Recovery",
          text = "Trueshot makes Aimed Shot ready to use again at once." },
      },
      builds = {
        { name = "The Sniper", mods = { "Steady Hand", "Perfect Shot", "Deadeye" },
          text = "Heavily aimed arrows, a volley that hits harder and crits more with each arrow." },
        { name = "The Quickdraw", mods = { "Snap Shot", "Full Quiver", "Quick Recovery" },
          text = "Every quick arrow carries your Aim: a deep quiver, and Aimed Shot ready again after every volley." },
        { name = "The Arcane Marksman", mods = { "Overflowing Aim", "Arcane Arrow", "Follow-Up Shot" },
          text = "A full-Aim Aimed Shot before Trueshot for a big Arcane blast, then a hard Arcane Shot." },
      },
    },
    { id = 89,
      name = "Rune of the Coiled Serpent",
      role = "Ranged DPS (Hunter, single target)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_CoiledSerpent",
      keywords = "hunter serpent sting chimera shot venom poison nature steady shot arcane shot bite execute " ..
          "single target",
      slots = { "Venom", "Fang", "Coil" },
      builtFrom = "Serpent Sting's ticks; Arcane Shot and Steady Shot on a stung enemy",
      spentWith = "Chimera Shot (the bite)",
      resource = "Venom, up to 10 on each enemy",
      core = "Each Steady Shot that hits casts your own Serpent Sting rank on its target, at no cost and off the " ..
          "global cooldown, renewing it if it is already there (without Serpent Sting known, Steady Shot does " ..
          "nothing extra). Venom builds on an enemy while your Serpent Sting is on it: 1 for each tick of the " ..
          "sting, and 1 for each Arcane Shot or Steady Shot that hits it. It holds up to 10 and fades with the " ..
          "sting. Each Venom makes your Nature damage to that enemy 2% stronger. Chimera Shot deals its usual " ..
          "damage, then bites for 45% of your ranged attack power plus 15% for each Venom as Nature damage, and " ..
          "spends all but 2 Venom (it renews the sting, as always). Chimera Shot on an enemy below 20% health " ..
          "bites 25% harder and spends none of its Venom. Steady Shot on an enemy with 10 Venom takes 1 sec off " ..
          "Chimera Shot's cooldown. For 6 sec after a bite, your Serpent Sting's ticks on that enemy give Venom " ..
          "50% faster.",
      loop = "Steady Shot to lay the sting, Arcane Shot and Steady Shot to build Venom, and Chimera Shot to bite " ..
          "once the Venom is high. Below 20% health, bite on cooldown.",
      mods = {
        { name = "Deep Coil",
          text = "An enemy holds up to 12 Venom instead of 10." },
        { name = "Lingering Venom",
          text = "Chimera Shot leaves 7 Venom instead of 2." },
        { name = "Twin Fangs",
          text = "Your Serpent Sting's ticks can critically strike, and each one that does adds 3 Venom instead " ..
              "of 1." },
        { name = "Lingering Toxin",
          text = "When your Serpent Sting ends, its Venom stays on the enemy for 8 sec. A new Serpent Sting within " ..
              "that time picks it back up." },
        { name = "Venom Splash",
          text = "Arcane Shot on a stung enemy also adds 1 Venom to every other stung enemy within 8 yards of it." },
        { name = "Gaping Fang",
          text = "The bite deals 19% of your ranged attack power for each Venom instead of 15%." },
        { name = "Spitting Cobra",
          text = "The bite also hits up to 2 other enemies within 8 yards of the target for 24% of its damage." },
        { name = "Paralytic Fang",
          text = "A bite with 8 or more Venom makes the enemy deal 10% less damage for 6 sec." },
        { name = "Rearming Fang",
          text = "A bite with 7 or more Venom takes 4 sec off Chimera Shot's cooldown, and your next Steady Shot " ..
              "within 6 sec adds 3 Venom." },
        { name = "Festering Bite",
          text = "A bite with 10 Venom also burns the enemy for 40% of the bite's damage as Nature damage over " ..
              "6 sec." },
        { name = "Serpent's Patience",
          text = "When an enemy reaches 10 Venom, your next Chimera Shot on it within 10 sec is ready at once and " ..
              "bites 25% harder, once every 20 sec." },
        { name = "Shed Skin",
          text = "When an enemy with 6 or more Venom dies, its Venom and your Serpent Sting jump to the nearest " ..
              "enemy within 15 yards." },
        { name = "Coiled Strike",
          text = "Steady Shot on an enemy with 10 Venom sets off a free bite at 30% strength that spends no Venom, " ..
              "once every 6 sec." },
        { name = "Venom Surge",
          text = "For 6 sec after a bite, Arcane Shot and Steady Shot add 2 Venom instead of 1." },
        { name = "Black Venom",
          text = "While an enemy holds 10 Venom, your Serpent Sting's ticks on it come twice as fast." },
      },
      builds = {
        { name = "The Viper", mods = { "Deep Coil", "Gaping Fang", "Coiled Strike" },
          text = "A deep well of Venom, a huge bite, and a Kill Shot that strikes twice." },
        { name = "The Cobra", mods = { "Lingering Venom", "Spitting Cobra", "Shed Skin" },
          text = "Venom that stays after each bite, spits on nearby enemies, and moves on when its target dies." },
        { name = "The Black Mamba", mods = { "Twin Fangs", "Rearming Fang", "Black Venom" },
          text = "Critical sting ticks for fast Venom, bites that rearm Chimera Shot, and a sting that races at 10." },
      },
    },
    { id = 52,
      name = "Rune of Scarlet Benediction",
      role = "Healer (Paladin or Priest, Holy)",
      roles = { "HEALER" },
      icon = "Ability_Rune_ScarletBenediction",
      keywords = "priest paladin holy healer evoker preservation echo renew power word shield holy shock flash " ..
          "heal greater heal holy light flash of light reversion spiritbloom temporal anomaly stasis crimson " ..
          "tide scarlet",
      slots = { "Echo", "Bloom", "Benediction" },
      builtFrom = "Holy Shock, Power Word: Shield or Renew (an Echo)",
      spentWith = "Holy Light, Flash of Light, Flash Heal or Greater Heal",
      resource = "Up to 4 Echoes; Benediction, up to 5",
      core = "Holy Shock, Power Word: Shield and Renew place a Scarlet Echo on their target for 15 sec. You can " ..
          "have 4 Echoes out at once; a fifth replaces your oldest. Your next Holy Light, Flash of Light, Flash " ..
          "Heal or Greater Heal releases every Echo you have within 40 yards: each Echoed ally is healed again for " ..
          "45% of that heal, and the Echo is gone. Each Echo released gives you a Benediction (30 sec, up to 5). " ..
          "With 5, your next of those heals also sets off a Crimson Burst, using all 5: up to 5 injured allies " ..
          "within 15 yards of its target are healed for 120% of it. Holy Shock on an enemy places an Echo on the " ..
          "most injured ally within 15 yards of you.",
      loop = "Echo up to 4 allies with your instants, then one big heal releases them; at 5 Benediction, a Crimson " ..
          "Burst.",
      mods = {
        { name = "Echoing Shock",
          text = "Holy Shock on an ally heals them for another 100% of your spell power and also places an Echo on " ..
              "the most injured ally within 10 yards of them, once every 12 sec." },
        { name = "Resonant Echo",
          text = "Released Echoes heal for 60% of the releasing heal instead of 45%." },
        { name = "Scarlet Bloom",
          text = "Renew (or Reversion) also plants a Bloom on its ally for as long as it lasts. Your next Holy " ..
              "Light, Flash of Light, Flash Heal or Greater Heal on that ally opens it: the most injured other ally " ..
              "within 10 yards is healed for 100% of your spell power." },
        { name = "Shielded Echo",
          text = "When an Echo placed by Power Word: Shield is released, its ally also gets an absorb of 30% of " ..
              "the releasing heal for 8 sec." },
        { name = "Renewing Echo",
          text = "Releasing an Echo on an ally with your Renew (or Reversion) renews it." },
        { name = "Reversion",
          text = "Renew becomes Reversion: it heals an ally for 25% of your spell power every 2 sec for 12 sec, " ..
              "twice as often while they are below half health. It places an Echo, as Renew does." },
        { name = "Echo Chamber",
          text = "When you release your Echoes, one of them heals but stays in place to be released again, once " ..
              "every 8 sec." },
        { name = "Vow of the Wounded",
          text = "A released Echo on an ally below 35% health heals for 90% of the releasing heal instead of 45%." },
        { name = "Lingering Light",
          text = "Each released Echo also heals its ally for another 20% of its heal over 4 sec." },
        { name = "Drifting Petals",
          text = "The first Echo you release each time drifts on: it places a new Echo on the most injured ally " ..
              "within 10 yards of it who has none, once every 10 sec." },
        { name = "Crimson Tide",
          text = "The Crimson Burst heals up to 8 allies instead of 5, and places an Echo on each ally it heals." },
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
        { name = "Holy Paladin", mods = { "Echoing Shock", "Vow of the Wounded", "Spiritbloom" },
          text = "Holy Shock Echoes two allies at once, and the big heal saves the lowest at 90%." },
        { name = "Holy Priest", mods = { "Shielded Echo", "Reversion", "Crimson Tide" },
          text = "Shields leave absorbs behind as they release, and a Crimson Burst at 5 Benediction Echoes " ..
              "everyone it heals." },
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
          "seeking heartwood evergreen seed drift blooming ground verdant surge grove",
      slots = { "Grove", "Seeking", "Bloom" },
      builtFrom = "Rejuvenation (stacking)",
      spentWith = "Swiftmend",
      resource = "Up to 3 Rejuvenations on each ally",
      core = "Rejuvenation stacks up to 3 times on one ally. Cast on an ally who has your Rejuvenation, it adds a " ..
          "Second, then a Third Rejuvenation: each extra one heals every 3 sec for half again as much as your " ..
          "Rejuvenation does, for 15 sec. Cast on an ally with all 3 (a full stack), it renews them all. " ..
          "Rejuvenation always stays on the ally you cast it on. Swiftmend heals 20% more for each extra Rejuvenation on its target, and the extra ones stay (your own " ..
          "Rejuvenation is used up as usual). Swiftmend also sends a stack seeking: it adds one to the most injured " ..
          "ally within 15 yards of its target who has your Rejuvenation and fewer than 3.",
      loop = "Stack Rejuvenation on whoever takes the hits, Swiftmend a full stack to spread a stack on.",
      mods = {
        { name = "Deep Roots",
          text = "Your extra Rejuvenations heal 20% more." },
        { name = "Fourfold Grove",
          text = "Rejuvenation stacks up to 4 times instead of 3 (a Fourth Rejuvenation)." },
        { name = "Heartwood",
          text = "Your own Rejuvenation heals 25% more for each extra Rejuvenation on its ally." },
        { name = "Tending Roots",
          text = "Your extra Rejuvenations heal 30% more on an ally below 50% health." },
        { name = "Barkwoven",
          text = "An ally with a full stack takes 6% less damage." },
        { name = "Far Seeking",
          text = "Swiftmend's seeking stack reaches allies within 30 yards of its target instead of 15, and heals " ..
              "20% more." },
        { name = "Evergreen",
          text = "Your Rejuvenations, your own and the extra ones, last 18 sec instead of 15." },
        { name = "Seed Drift",
          text = "When one of your extra Rejuvenations runs out, it drifts to the most injured ally within 20 yards " ..
              "who has your Rejuvenation and fewer than 3, with 6 sec left." },
        { name = "Swift Seeding",
          text = "Swiftmend sends its seeking stack to 2 allies instead of 1." },
        { name = "Quickening Grove",
          text = "Swiftmend on a full stack does not use up your own Rejuvenation there." },
        { name = "Verdant Swiftmend",
          text = "Swiftmend heals 40% more for each extra Rejuvenation instead of 20%." },
        { name = "Overgrowth",
          text = "Swiftmend on a full stack also heals up to 4 injured allies within 10 yards for 50% of its heal." },
        { name = "Grove Shelter",
          text = "When you fill an ally's stack or renew a full one, they get an absorb of 60% of your spell power " ..
              "for 6 sec, once every 12 sec for each ally." },
        { name = "Blooming Ground",
          text = "Swiftmend on a full stack leaves blooms on the ground for 6 sec: each second, allies within 8 " ..
              "yards are healed for 15% of your spell power." },
        { name = "Verdant Surge",
          text = "When you fill an ally's stack, your next Rejuvenation within 10 sec costs no mana and adds 2 " ..
              "stacks, once every 12 sec." },
      },
      builds = {
        { name = "The Deep Grove", mods = { "Fourfold Grove", "Evergreen", "Verdant Swiftmend" },
          text = "Four Rejuvenations on each ally, lasting longer, then a big Swiftmend." },
        { name = "The Wild Garden", mods = { "Deep Roots", "Swift Seeding", "Overgrowth" },
          text = "Swiftmend spreads stacks to two allies and splashes healing on allies nearby." },
        { name = "The Patient Root", mods = { "Heartwood", "Quickening Grove", "Grove Shelter" },
          text = "Full stacks that heal more, survive Swiftmend and bring an absorb." },
      },
    },
    { id = 54,
      name = "Rune of Iron Reckoning",
      role = "Tank (Warrior, Protection)",
      roles = { "TANK" },
      icon = "Ability_Rune_IronReckoning",
      keywords = "warrior protection tank shield block shield slam bulwark absorb block blocked aftershock brand " ..
          "bleed iron reckoning",
      slots = { "Impact", "Empowerment", "Hold" },
      builtFrom = "Shield Block (the Iron Bulwark)",
      spentWith = "Shield Slam (the Iron impact)",
      resource = "What the bulwark absorbed, for 14 sec",
      core = "Shield Block raises an Iron Bulwark around you for 14 sec: a shield that absorbs damage from every " ..
          "side, up to 60% of your maximum health. Each attack you block while it holds heals you for 1.2% of your " ..
          "maximum health. Shield Slam takes 5 sec off Shield Block's cooldown, and each attack you block while the " ..
          "bulwark holds takes 1 sec off it, once every 2 sec. " ..
          "Your first Shield Slam within those 14 sec releases the Iron impact: 20% of that Shield Slam's damage " ..
          "plus everything the bulwark has absorbed (that part at most 150% of your attack power), dealt to its " ..
          "target and every enemy within 8 yards of you. The bulwark stays up. The impact heals you for 10.5% of " ..
          "your maximum health for each enemy it hits (counted as at least 2 and at most 8: 21% to 84%). Before " ..
          "that Shield Slam, each attack you block makes the impact 5% stronger (up to 40%), and once you have " ..
          "blocked 4 it reaches 10 yards.",
      loop = "Shield Block, block attacks while the bulwark holds, then Shield Slam to release the impact.",
      mods = {
        { name = "Crushing Reprisal",
          text = "The Iron impact deals 30% more damage." },
        { name = "Wide Reckoning",
          text = "The Iron impact deals 30% more damage to every enemy it hits other than its first target." },
        { name = "Immovable",
          text = "The Iron impact is released when the bulwark ends (time runs out or its shield breaks) instead of " ..
              "on Shield Slam, for 25% more. Shield Slam in the bulwark still adds 20% of its damage." },
        { name = "Aftershock",
          text = "The Iron impact cracks the ground for 4 sec: each second, enemies within 8 yards of you take 15% " ..
              "of the impact's damage." },
        { name = "Iron Brand",
          text = "The Iron impact also deals 25% of your attack power to its first target, and that enemy takes 10% " ..
              "more damage from your Shield Slam for 6 sec." },
        { name = "Retaliation",
          text = "Each attack you block makes the impact 8% stronger instead of 5% (up to 64%)." },
        { name = "Shaking Ground",
          text = "Each attack you block also adds 1 yard to the impact's reach, up to 12 yards." },
        { name = "Stored Force",
          text = "The bulwark's absorbed damage counts for up to 200% of your attack power in the impact instead " ..
              "of 150%." },
        { name = "Echoing Slam",
          text = "Your second Shield Slam in the same bulwark adds half of what the bulwark has absorbed since the " ..
              "impact (at most 75% of your attack power) to its damage." },
        { name = "Rending Impact",
          text = "Enemies the Iron impact hits bleed for 30% of its damage over 6 sec." },
        { name = "Fortified Bulwark",
          text = "The Iron Bulwark absorbs 20% more (up to 72% of your maximum health)." },
        { name = "Shielded Advance",
          text = "Shield Slam gives you 20% movement speed and a shield that absorbs 3.6% of your maximum health, " ..
              "both for 4 sec." },
        { name = "Commanding Force",
          text = "The Iron impact causes 60% more threat, and the enemies it hits deal you 4% less damage for 6 " ..
              "sec." },
        { name = "Last Bastion",
          text = "While you are below 50% health, each attack you block in the bulwark heals you for 2.5% of your " ..
              "maximum health instead of 1.2%." },
        { name = "Wall of Iron",
          text = "The Iron impact also heals you for 6% of your maximum health (15% while you are below 35% " ..
              "health), once every 10 sec." },
      },
      builds = {
        { name = "The Anvil", mods = { "Immovable", "Retaliation", "Fortified Bulwark" },
          text = "Let the bulwark soak hits, then release a stronger impact when it ends." },
        { name = "The Earthshaker", mods = { "Wide Reckoning", "Shaking Ground", "Commanding Force" },
          text = "Block to widen the impact and hold a whole group of enemies on you." },
        { name = "The Iron Wall", mods = { "Crushing Reprisal", "Stored Force", "Wall of Iron" },
          text = "Let the bulwark soak more for a hard-hitting impact that also heals you." },
      },
    },
    { id = 55,
      name = "Rune of the Crimson Tempo",
      role = "Melee DPS (Warrior, Arms or Fury)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_CrimsonTempo",
      keywords = "warrior arms fury mortal strike bloodthirst tempo beat crescendo wave overpower slam whirlwind " ..
          "execute rend heroic strike cleave hamstring victory rush rolling thunder accelerando",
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
          "and a Crescendo Wave hits its target and every other enemy within 8 yards of it for 57% of your " ..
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
          text = "Each Beat you gain also strikes another enemy within 8 yards of your target for 30% of your " ..
              "weapon damage." },
        { name = "Thundering Crescendo",
          text = "The Crescendo Wave deals 50% more to the other enemies it hits." },
        { name = "Bloodied Crescendo",
          text = "The Crescendo also makes its target bleed for 60% of its damage over 6 sec." },
        { name = "Executioner's Crescendo",
          text = "After a Crescendo, your next Execute within 5 sec can be used at any health, costs no Rage and " ..
              "deals 80% more." },
        { name = "Rolling Thunder",
          text = "1 sec after a Crescendo, a second Crescendo Wave rolls out from its target at 40% strength." },
        { name = "Overpowering Crescendo",
          text = "A Crescendo lets you use Overpower for 5 sec, as if your target had dodged." },
        { name = "Battle Trance",
          text = "A Crescendo gives you 20 Rage." },
        { name = "Second Wind",
          text = "A Crescendo heals you for 3% of your maximum health." },
        { name = "Lingering Tempo",
          text = "The new Tempo after a Crescendo starts with 1 Beat, once every 15 sec." },
        { name = "Accelerando",
          text = "Each Crescendo takes 1.5 sec off Mortal Strike's and Bloodthirst's cooldown, and your next one " ..
              "within 6 sec adds a Beat." },
        { name = "Victorious Cadence",
          text = "A Crescendo lets you use Victory Rush for 10 sec. Victory Rush adds a Beat like your other " ..
              "abilities." },
      },
      builds = {
        { name = "The Conductor", mods = { "Fifth Beat", "Bloodied Crescendo", "Battle Trance" },
          text = "Build to 5 Beats for a bigger Crescendo that leaves a bleed and gives Rage back." },
        { name = "The Whirlwind", mods = { "Sweeping Rhythm", "Thundering Crescendo", "Second Wind" },
          text = "For groups: every Beat and Crescendo Wave also hits the enemies around your target." },
        { name = "The Headsman", mods = { "Quickened Tempo", "Executioner's Crescendo", "Accelerando" },
          text = "A longer Tempo, Crescendos that come round faster, and each one makes your next Execute free at " ..
              "any health." },
      },
    },
    { id = 56,
      name = "Rune of the Festering Host",
      role = "Melee DPS (Death Knight, Unholy)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_FesteringHost",
      keywords = "death knight unholy death coil blood boil ghoul husk feast consume frenzy full feast volley " ..
          "army of the dead cooldown disease plague frost fever blood plague rotting plague scourge strike",
      slots = { "Horde", "Feast", "Legion" },
      builtFrom = "Your diseases' ticks and Scourge Strike on them (a Ghoul)",
      spentWith = "Death Coil and Blood Boil (consume up to 5)",
      resource = "Festering Ghouls, up to 25",
      core = "Your Frost Fever and Blood Plague raise Festering Ghouls: every 2nd time they deal damage, a Ghoul " ..
          "rises beside that enemy, and Scourge Strike on an enemy with either disease raises one too. You can " ..
          "have up to 25; a new one replaces the oldest. A Ghoul stays 15 sec and attacks its enemy every 2 sec " ..
          "for 10.8% of your " ..
          "attack power as Shadow damage; when that enemy dies it turns on your target or the nearest enemy in the " ..
          "fight. Death Coil consumes up to 5 Ghouls (the nearest its target): for each, it deals 25% more damage " ..
          "and 60% of your attack power more as Shadow damage, so eating a Ghoul is worth more than its last bites; " ..
          "Blood Boil consumes up to 5 (the nearest you) the same way. Whenever you have 8 or more Ghouls out, " ..
          "they frenzy, attacking 150% faster for 5 sec, once every 30 sec. A Death Coil that consumes 5 Ghouls is " ..
          "a full feast: it flies as a volley of 3 coils, at your target and up to 2 enemies near it, each giving " ..
          "a different disease: Frost Fever, Blood Plague and Rotting Plague.",
      loop = "Keep your diseases up so Ghouls pile up, then Death Coil or Blood Boil to feast on 5 at a time.",
      mods = {
        { name = "Swollen Ghouls",
          text = "Your Ghouls' attacks deal 40% more damage." },
        { name = "Shambling Horde",
          text = "Scourge Strike on an enemy with your Frost Fever or Blood Plague raises 2 Ghouls instead of 1, " ..
              "and they attack at once." },
        { name = "Enduring Ghouls",
          text = "Ghouls stay 25 sec instead of 15." },
        { name = "Gnawing Ghouls",
          text = "Each Ghoul attack adds 1 sec to your Frost Fever and Blood Plague on its enemy (never past their " ..
              "full duration)." },
        { name = "Plagueborn",
          text = "Every hit of your Frost Fever or Blood Plague raises a Ghoul, not every 2nd." },
        { name = "Gluttonous Feast",
          text = "Death Coil and Blood Boil consume up to 8 Ghouls instead of 5." },
        { name = "Corpse Echo",
          text = "Each Ghoul consumed has a 20% chance to raise a new Ghoul beside its enemy." },
        { name = "Bursting Feast",
          text = "Each Ghoul consumed bursts on its enemy for 25% of your attack power as Shadow damage, and 40% of " ..
              "that to other enemies within 6 yards, giving them both diseases." },
        { name = "Runic Feast",
          text = "Consuming 3 or more Ghouls at once makes your rune closest to ready usable at once." },
        { name = "Grave Feast",
          text = "Each Ghoul consumed heals you for 1% of your maximum health (up to 5% for each Death Coil or " ..
              "Blood Boil)." },
        { name = "Endless Frenzy",
          text = "Your Ghouls' frenzy lasts 10 sec instead of 5, and starting it raises 3 Ghouls beside your " ..
              "target." },
        { name = "Frenzied Feast",
          text = "While your Ghouls are frenzied, each one consumed adds 40% damage instead of 25%, and Death " ..
              "Coil's extra damage is 90% of your attack power a Ghoul instead of 60%." },
        { name = "Plague Volley",
          text = "The coils of a full feast deal 30% more, and each raises 2 Ghouls beside its enemy." },
        { name = "Ebon Plague",
          text = "Enemies hit by a Death Coil or Blood Boil that consumed Ghouls take 15% more Shadow damage from " ..
              "you for 8 sec." },
        { name = "Restless Legion",
          text = "Army of the Dead's cooldown is reduced to 4 min. With Night of the Dead it is 3 min (rank 1) or " ..
              "2 min (rank 2)." },
      },
      builds = {
        { name = "The Glutton", mods = { "Plagueborn", "Gluttonous Feast", "Ebon Plague" },
          text = "Ghouls on every disease tick, and Death Coils that eat 8 of them." },
        { name = "The Necromancer", mods = { "Enduring Ghouls", "Bursting Feast", "Plague Volley" },
          text = "A long-lived horde, bursting as you feast, and full feasts that raise more." },
        { name = "The Frenzied", mods = { "Swollen Ghouls", "Runic Feast", "Frenzied Feast" },
          text = "Frenzy the horde, then feast for 40% a Ghoul with runes coming back." },
      },
    },
    { id = 57,
      name = "Rune of the Returning Glaive",
      role = "Melee DPS (Demon Hunter, Havoc)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_ReturningGlaive",
      keywords = "demon hunter havoc throw glaive recall chaos strike charge anchor blade dance ricochet stun " ..
          "critical rebound attack speed blur shadow",
      slots = { "Anchor", "Recall", "Fury" },
      builtFrom = "Chaos Strike, Blade Dance",
      spentWith = "Recall Glaive",
      resource = "Charges, up to 5 (7)",
      core = "Throw Glaive buries your glaive in its first target for 10 sec. That enemy is Anchored, and while the " ..
          "glaive is buried, Throw Glaive's button becomes Recall Glaive. Hitting the Anchored enemy adds Charges " ..
          "to the glaive, up to 5: Chaos Strike adds 1 (and deals 15% more for each Charge already there), and " ..
          "Blade Dance adds 1 per dance. A Chaos Strike that critically strikes the Anchored enemy adds 2 Charges " ..
          "instead of 1. Recall Glaive, or the 10 sec running out, pulls the glaive back to your hand: every enemy " ..
          "within 1.5 yards of the line between you and it takes 120% of your attack power plus 15% for each " ..
          "Charge as Shadow damage, and the Anchored enemy takes 50% more. This can critically strike and is " ..
          "raised by your Shadow damage bonuses. When the Anchored enemy dies, the glaive recalls at once, at " ..
          "full strength, from where it fell.",
      loop = "Throw Glaive to bury it, Chaos Strike that enemy to 5 Charges, then Recall Glaive through the line.",
      mods = {
        { name = "Deep Anchor",
          text = "The glaive stays buried 15 sec instead of 10 and holds up to 7 Charges." },
        { name = "Twin Glaives",
          text = "Throw Glaive also buries a second glaive in the enemy it bounces to (the same enemy if none). It " ..
              "shares the first glaive's Charges, and its recall deals 30% of the first's." },
        { name = "Searing Anchor",
          text = "The Anchored enemy takes 4% of your attack power as Shadow damage every second." },
        { name = "Dancing Anchor",
          text = "Blade Dance on the Anchored enemy adds 2 Charges per dance instead of 1." },
        { name = "Barbed Anchor",
          text = "Throw Glaive buries the glaive with 2 Charges already in it." },
        { name = "Wide Recall",
          text = "The recall hits enemies within 3 yards of its line instead of 1.5." },
        { name = "Rending Recall",
          text = "Enemies the recall hits also bleed for 20% of its damage over 6 sec." },
        { name = "Ricochet Recall",
          text = "The recall bounces once to the nearest enemy within 10 yards of the Anchored enemy and back, " ..
              "hitting enemies along both lines for 50% of its damage." },
        { name = "Shattering Recall",
          text = "A recall with 5 or more Charges stuns every enemy it hits for 1 sec, and the Anchored enemy for " ..
              "2 sec." },
        { name = "Whetted Edge",
          text = "Each Charge raises the recall's critical strike chance by 4%." },
        { name = "Hungering Glaive",
          text = "Catching the glaive gives you 5 Rage for each Charge it held." },
        { name = "Glaive Momentum",
          text = "Catching the glaive with 5 or more Charges takes 4 sec off Throw Glaive's cooldown." },
        { name = "Blurred Catch",
          text = "Catching the glaive with 5 or more Charges gives you Blur for 4 sec, and your Chaos Strikes deal " ..
              "25% more while it lasts." },
        { name = "Rebound Throw",
          text = "Catching the glaive with 5 or more Charges throws it again at once at the nearest enemy, burying " ..
              "it with 2 Charges. This can happen once every 15 sec." },
        { name = "Glaive Frenzy",
          text = "Catching the glaive raises your attack speed by 3% for each Charge it held, for 8 sec." },
      },
      builds = {
        { name = "The Harpooner", mods = { "Deep Anchor", "Rending Recall", "Hungering Glaive" },
          text = "Build up to 7 Charges for one huge recall that bleeds and refills your Rage." },
        { name = "The Ricochet", mods = { "Twin Glaives", "Wide Recall", "Glaive Momentum" },
          text = "Two glaives and wider recall lines, with Throw Glaive back sooner." },
        { name = "The Fel Dancer", mods = { "Dancing Anchor", "Shattering Recall", "Glaive Frenzy" },
          text = "Dance the glaive full, shatter the pack with the recall, and swing faster after the catch." },
      },
    },
    { id = 58,
      name = "Rune of the Condemned",
      role = "Melee DPS (Warrior, Arms)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_Condemned",
      keywords = "warrior arms rend condemned wound execute sentence axe mortal strike slam bleed critical rage " ..
          "headsman oath",
      slots = { "Cut", "Sentence", "Oath" },
      builtFrom = "Rend (the Condemned), then Mortal Strike, Slam and Rend's ticks (Wounds)",
      spentWith = "Execute at 5 Wounds (the Sentence)",
      resource = "Wounds on the Condemned, 1-5",
      core = "Rend marks its target as Condemned for 30 sec. Only one enemy can be Condemned at a time: Rend on " ..
          "another enemy moves the mark and clears its Wounds; Rend on the same enemy renews it. Hitting the " ..
          "Condemned carves Wounds into it, up to 5: Mortal Strike carves 2, Slam 1, and every other tick of your " ..
          "Rend on the Condemned carves 1. Each Wound makes your Physical damage to that enemy 3% higher. At 5 " ..
          "Wounds (3 if it is below 20% health), Execute can be used on the Condemned at any health. That Execute " ..
          "is the Sentence: it hits as usual, and an axe falls with it for 70% of your attack power per Wound as " ..
          "Physical damage. The Wounds are spent. The axe is raised by your Physical damage bonuses.",
      loop = "Rend to Condemn, then Mortal Strike and Slam it to 5 Wounds while Rend ticks; then Execute.",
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
          text = "A critical Mortal Strike or Slam on the Condemned carves 1 more Wound and gives you back 5 Rage." },
        { name = "Heavy Sentence",
          text = "The Sentence's axe deals 30% more." },
        { name = "Public Execution",
          text = "The axe deals 10% more, and also strikes every other enemy within 8 yards of the Condemned " ..
              "for 25% of its damage." },
        { name = "Bleeding Sentence",
          text = "The Sentence also makes the Condemned bleed for 15% of the axe's damage over 6 sec." },
        { name = "Headsman's Due",
          text = "A Sentence that kills the Condemned moves the mark to the nearest enemy within 10 yards and " ..
              "carves 3 Wounds into it." },
        { name = "Final Sentence",
          text = "The axe deals 60% more to an enemy below 35% health." },
        { name = "Blood Price",
          text = "Each Sentence gives you 20 Rage." },
        { name = "Grim Resolve",
          text = "Each Sentence heals you for 4% of your maximum health." },
        { name = "Open Wounds",
          text = "After a Sentence, 1 Wound stays on the Condemned." },
        { name = "Bloodsworn Oath",
          text = "Rend on the Condemned carves 2 Wounds and gives you 10 Rage. This can happen once every 15 sec." },
        { name = "Wrathful Oath",
          text = "For 8 sec after a Sentence, Mortal Strike on the Condemned carves 3 Wounds instead of 2." },
      },
      builds = {
        { name = "The Axeman", mods = { "Deep Cuts", "Heavy Sentence", "Blood Price" },
          text = "Carve 5 Wounds, drop a heavier axe, get Rage back, and repeat." },
        { name = "The Long Sentence", mods = { "Patient Blade", "Bleeding Sentence", "Open Wounds" },
          text = "Build to 7 Wounds for a bigger axe that bleeds and leaves a Wound behind." },
        { name = "The Gallows", mods = { "Rending Cuts", "Public Execution", "Wrathful Oath" },
          text = "Rend grows with each Wound, the axe hits the enemies around the Condemned, and the next " ..
              "Wounds come fast." },
      },
    },
    { id = 59,
      name = "Rune of the Final Verdict",
      role = "Melee DPS (Paladin, Retribution)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_FinalVerdict",
      keywords = "paladin retribution zeal verdict judgement crusader strike divine storm exorcism hammer of wrath " ..
          "holy hammer sentence",
      slots = { "Zeal", "Verdict", "Sentence" },
      builtFrom = "Crusader Strike, Divine Storm, Exorcism, Hammer of Wrath",
      spentWith = "Judgement (the Verdict)",
      resource = "Zeal, up to 5",
      core = "Crusader Strike, Divine Storm, Exorcism and Hammer of Wrath each give you 1 Zeal. You hold up to 5; " ..
          "Zeal lasts 20 sec, renewed each time you gain more. Judgement spends all your Zeal and calls the Verdict " ..
          "on its target: a hammer of Light dealing 40% of your power plus 45% of your power for each Zeal spent " ..
          "(265% at 5), as Holy damage. Your power is the higher of your Holy spell power and half your attack " ..
          "power. The Verdict can critically strike. A critical Crusader Strike gives 1 more Zeal. A Verdict that " ..
          "leaves its target below 20% health finishes Hammer of Wrath's cooldown.",
      loop = "Crusader Strike, Divine Storm, Exorcism and Hammer of Wrath build Zeal; Judgement spends it.",
      mods = {
        { name = "Fervent Strikes",
          text = "Crusader Strike gives 2 Zeal instead of 1." },
        { name = "Exorcist Zeal",
          text = "Exorcism gives 2 Zeal instead of 1, and casts 50% faster." },
        { name = "Hammer's Fervor",
          text = "Hammer of Wrath gives 3 Zeal instead of 1. A Verdict that finishes Hammer of Wrath's cooldown " ..
              "also gives you 1 Zeal." },
        { name = "Storm of Zeal",
          text = "Divine Storm gives 1 Zeal for each enemy it hits, up to 3 (2 if it hits only one)." },
        { name = "Swift Judgement",
          text = "Judgement's cooldown is 8 sec instead of 10: more Verdicts, each with less Zeal." },
        { name = "Heavy Hammer",
          text = "The Verdict deals 25% more." },
        { name = "Echoing Verdict",
          text = "1.5 sec after the Verdict, a second hammer falls on the same enemy for 30% of its damage." },
        { name = "Storm Verdict",
          text = "The Verdict also strikes every other enemy within 8 yards of its target for 25% of its damage, " ..
              "40% if your Divine Storm hit them in the last 6 sec." },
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
        { name = "Hammer's Sentence",
          text = "A Verdict that spends 5 Zeal finishes Hammer of Wrath's cooldown and lets you use it on its " ..
              "target whatever its health for 8 sec." },
      },
      builds = {
        { name = "The Executioner", mods = { "Fervent Strikes", "Heavy Hammer", "Final Judgement" },
          text = "Crusader Strike builds Zeal twice as fast for a heavier Verdict that finishes low-health enemies." },
        { name = "The Exorcist", mods = { "Exorcist Zeal", "Exorcist Verdict", "Sentence" },
          text = "Exorcism builds Zeal fast, and each Verdict readies an instant Exorcism." },
        { name = "The Storm", mods = { "Storm of Zeal", "Storm Verdict", "Burning Sentence" },
          text = "Divine Storm builds Zeal on a pack, and the Verdict crashes through the whole group." },
      },
    },
    { id = 91,
      name = "Rune of the Radiant Blade",
      role = "Melee DPS (Paladin, Retribution)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_RadiantBlade",
      keywords = "paladin retribution holy light divine guidance divine storm crusader strike judgement holy shock " ..
          "light sear searing lance sunburst radiant blade echo sword seared sky aoe",
      slots = { "Guidance", "Echo", "Sear" },
      builtFrom = "Crusader Strike and Judgements (2 each), your other melee abilities (1)",
      spentWith = "Divine Storm (the Radiant Echo)",
      resource = "Divine Guidance, up to 10",
      core = "Your melee abilities give Divine Guidance when they land: Crusader Strike and Judgements 2, any other " ..
          "1 (once a cast). You hold up to 10; it lasts 20 sec, renewed each time you gain more. A Judgement also " ..
          "Sears its target for 10 sec. Divine Storm spends all your Guidance: 0.5 sec later a Radiant Echo sweeps " ..
          "out from you, dealing 100% of Divine Storm's hit plus 15% for each Guidance spent (250% at 10) as Holy " ..
          "damage to every enemy within 8 yards. A Crusader Strike that leaves you holding 5 or more Guidance calls " ..
          "a Radiant Blade down on its target: it lands 0.45 sec later for 70% of your power as Holy damage to it " ..
          "and every enemy within 5 yards. Holy Shock becomes Light Sear (6 sec cooldown): on an enemy with no " ..
          "other enemy within 8 yards of it, a Searing Lance falls from the sky for 110% of your power; among " ..
          "others, a Sunburst strikes it and every enemy within 8 yards for 50% of that (5% less for each enemy " ..
          "past the second, 25% at least); a Seared target takes both, and its mark is spent. Light Sear deals 4% " ..
          "more for each Guidance you hold. Your power is the higher of your Holy spell power and half your attack " ..
          "power. The Echo, the Lance, the Sunburst and the Blade can critically strike.",
      loop = "Crusader Strike and Judgement build Guidance (from 5, each Crusader Strike calls a Blade); Divine " ..
          "Storm spends it on the Echo. Light Sear on cooldown, on a Seared target when you can.",
      mods = {
        { name = "Boundless Guidance",
          text = "You hold up to 15 Guidance, and each Guidance Divine Storm spends adds 30% to the Echo instead " ..
              "of 15%." },
        { name = "Crusader's Calling",
          text = "Crusader Strike gives 3 Guidance, and calls a Radiant Blade from 4 Guidance instead of 5." },
        { name = "Judged by Light",
          text = "Judgements give 5 Guidance instead of 2." },
        { name = "Guided Fervor",
          text = "Every second melee swing that lands gives a Guidance, and each Guidance you hold gives you 2% " ..
              "attack speed." },
        { name = "Patient Light",
          text = "Divine Storm keeps 2 of the Guidance it spends: the Echo counts it all, and you start again " ..
              "from 2." },
        { name = "Twin Echo",
          text = "0.5 sec after the Echo, a second Echo sweeps out for 50% of its damage." },
        { name = "Blade Tempest",
          text = "An Echo that spent 7 or more Guidance also calls a Radiant Blade down on each of the 3 nearest " ..
              "enemies it struck." },
        { name = "Mending Echo",
          text = "The Echo heals you and each ally within 8 yards for 5% of all the damage it dealt." },
        { name = "Exposing Light",
          text = "Enemies the Echo strikes take 15% more damage from the Echo, Light Sear, the Blades and Scorched " ..
              "Ground for 6 sec." },
        { name = "Searing Echo",
          text = "The Echo Sears every enemy it strikes, and Light Sear also sends a Searing Lance for 50% at " ..
              "every other Seared enemy within 8 yards of its target, spending their marks." },
        { name = "Piercing Lance",
          text = "The Searing Lance deals 40% more." },
        { name = "Wide Sunburst",
          text = "The Sunburst reaches 12 yards and deals 30% more." },
        { name = "Scorched Ground",
          text = "Light Sear leaves the ground burning for 6 sec: each second it deals 4% of the Lance's damage to " ..
              "every enemy within 8 yards." },
        { name = "Consuming Light",
          text = "Light Sear spends up to 5 Guidance for 45% more damage each, instead of 4% for each held." },
        { name = "Echoing Sear",
          text = "The Echo finishes Light Sear's cooldown, and your next Light Sear deals 25% more." },
      },
      builds = {
        { name = "The Storm of Light", mods = { "Boundless Guidance", "Twin Echo", "Scorched Ground" },
          text = "Hoard 15 Guidance for a huge Echo that sweeps twice, and burn the pack with Light Sear." },
        { name = "The Lance", mods = { "Patient Light", "Exposing Light", "Consuming Light" },
          text = "Keep Guidance after every storm, expose your target, and pour Guidance into Light Sear." },
        { name = "The Sword Rain", mods = { "Crusader's Calling", "Blade Tempest", "Piercing Lance" },
          text = "Blades fall from 4 Guidance, a big Echo rains three more, and the Lance strikes deep." },
      },
    },
    { id = 92,
      name = "Rune of the Veilblade",
      role = "Melee DPS (Rogue)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_Veilblade",
      keywords = "rogue combat subtlety assassination combo points secret technique shadow stalker blade flurry " ..
          "vanish cleave finisher generator crimson tempest bleed rupture ambush garrote backstab stealth veil " ..
          "shadow",
      slots = { "Opening", "Technique", "Stalker" },
      builtFrom = "Your combo point generators (5 points each during Secret Technique)",
      spentWith = "Your finishers (they cleave ahead during Secret Technique)",
      resource = "Combo points: each one spent hastens Secret Technique and Shadow Stalker",
      core = "Blade Flurry becomes Secret Technique (2 min cooldown): for 15 sec, your combo point generators give " ..
          "5 combo points when they hit; your damaging finishers also strike up to 5 more enemies within 10 yards " ..
          "in front of you for 50% of their hit (these cannot critically strike again), and Rupture leaves them a " ..
          "Veiled Rupture of 50% of its bleed; your finishers cost 20% less Energy; and Backstab, Ambush and " ..
          "Garrote work from any side. Vanish becomes Shadow Stalker (90 sec cooldown): for 15 sec you deal 15% " ..
          "more damage, and Ambush, Garrote and Premeditation work without Stealth and from any side (not Cheap " ..
          "Shot or Sap); it does not stealth you or drop threat. Each combo point you spend takes 1 sec off both " ..
          "cooldowns. Generators: Sinister Strike, Backstab, Hemorrhage, Ghostly Strike, Gouge, Ambush, Garrote, " ..
          "Shiv and Mutilate; in Cat Form, Claw, Rake, Shred, Mangle, Ravage and Pounce. All three abilities " ..
          "work in Cat Form.",
      loop = "Secret Technique on cooldown: a generator, then a 5-point finisher, again and again. Shadow Stalker " ..
          "for Ambush and Garrote; every finisher brings both back sooner.",
      mods = {
        { name = "Crimson Opening",
          text = "During Secret Technique, your generators make their target bleed for 40% of the damage they dealt " ..
              "over 6 sec, added to what is left of it." },
        { name = "Sweeping Shadows",
          text = "During Secret Technique, your generators also strike up to 3 more enemies within 10 yards in " ..
              "front of you for 30% of their hit." },
        { name = "Stalker's Opportunity",
          text = "During Shadow Stalker, your generators cost 30% less Energy and deal 20% more damage." },
        { name = "Quickened Veil",
          text = "A generator's critical strike takes 2 more sec off Secret Technique and Shadow Stalker." },
        { name = "Throat Slit",
          text = "Your generators deal 50% more damage to enemies below 35% health, and each one there takes 1 more " ..
              "sec off Secret Technique." },
        { name = "Crimson Tempest",
          text = "Slice and Dice becomes Crimson Tempest (35 Energy finisher): 30% attack speed for 9 sec at 1 " ..
              "combo point up to 21 sec at 5. Every finisher you use, Crimson Tempest too, leaves a bleed on " ..
              "its target: 1 stack a combo point (10 at most, each enemy its own, renewed by each finisher), " ..
              "each stack bleeding it for 20% of your attack power every 2 sec, for 6 sec at 1 point up to 14 " ..
              "sec at 5. During Secret Technique it also lands on up to 5 more enemies in front of you, at full " ..
              "stacks." },
        { name = "Crimson Crescendo",
          text = "During Secret Technique, your damaging finishers make each enemy they strike bleed for 50% of the " ..
              "damage it took over 6 sec, added to what is left of it." },
        { name = "Fan of Blades",
          text = "Secret Technique strikes up to 8 more enemies instead of 5, for 60% of the hit instead of 50%." },
        { name = "Relentless Tempo",
          text = "A finisher of 5 combo points gives you 15 Energy back." },
        { name = "Severance",
          text = "A damaging finisher that kills its target gives you 5 combo points on the nearest enemy within 10 " ..
              "yards and takes 5 sec off Secret Technique." },
        { name = "Death from Every Direction",
          text = "During Shadow Stalker, your generators also strike up to 3 more enemies within 8 yards of their " ..
              "target for 50% of their hit." },
        { name = "Lingering Shadows",
          text = "During Shadow Stalker, each finisher of 5 combo points makes it last 1 sec longer (8 sec more at " ..
              "most)." },
        { name = "Veiled Mark",
          text = "Shadow Stalker marks your target for 15 sec: it takes 20% more damage from you. If it dies, the " ..
              "mark passes to your next hostile target for the time left." },
        { name = "Veil of Blood",
          text = "During Shadow Stalker, your abilities that hit an enemy bleeding from you deal 20% more as Shadow " ..
              "damage (once a sec)." },
        { name = "Final Performance",
          text = "As Shadow Stalker ends, up to 6 enemies within 10 yards in front of you share 40% of the direct " ..
              "damage your finishers dealt their targets during it, as Shadow damage." },
      },
      builds = {
        { name = "The Bleeding Massacre", mods = { "Crimson Opening", "Crimson Tempest", "Veil of Blood" },
          text = "Bleed the whole pack: Crimson Tempest stacks on everything ahead, and Shadow Stalker turns your " ..
              "bleeds into Shadow damage." },
        { name = "The Pack Executioner", mods = { "Sweeping Shadows", "Fan of Blades", "Death from Every Direction" },
          text = "Generators and finishers both carve through the pack, hardest when the two cooldowns line up." },
        { name = "The Endless Assault", mods = { "Stalker's Opportunity", "Relentless Tempo", "Lingering Shadows" },
          text = "Cheaper generators, Energy back from every finisher, and a Shadow Stalker that keeps going." },
      },
    },
    { id = 63,
      name = "Rune of the Rising Dragon",
      role = "Melee DPS (Monk, Windwalker)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_RisingDragon",
      keywords = "monk windwalker dragon coil rising sun kick tiger palm blackout kick fists of fury spinning crane " ..
          "kick whirling dragon punch jade serpent nature combo",
      slots = { "Flow", "Dragon", "Spirit" },
      builtFrom = "Every new Windwalker strike (Dragon Coils)",
      spentWith = "Rising Sun Kick (Rising Dragon)",
      resource = "Dragon Coils, up to 5",
      core = "Each Windwalker strike you use (Tiger Palm, Blackout Kick, Rising Sun Kick, Fists of Fury, Spinning " ..
          "Crane Kick, Whirling Dragon Punch) adds a Dragon Coil if it is not the same strike as the one before it. " ..
          "You hold up to 5 Coils; they last 15 sec, renewed each time you gain one. Each Coil makes your " ..
          "Windwalker strikes deal 2% more. A whole Fists of Fury channel counts as one strike. Rising Sun Kick " ..
          "with 5 Coils becomes Rising Dragon: it kicks as usual, spends the Coils, and a jade dragon bursts from " ..
          "its target for 75% of your attack power as Nature damage. The dragon can critically strike.",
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
        { name = "Dragon's Spirit",
          text = "For 8 sec after Rising Dragon, your Windwalker strikes deal 10% more, and each one that lands " ..
              "looses a jade serpent at its target for 15% of your attack power as Nature damage." },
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
        { name = "The Serpent", mods = { "Unbroken Flow", "Serpent's Wake", "Dragon's Spirit" },
          text = "Every dragon readies Whirling Dragon Punch and sends jade serpents after each strike that follows." },
      },
    },
    { id = 60,
      name = "Rune of the Sworn Aegis",
      role = "Tank (Paladin, Protection)",
      roles = { "TANK" },
      icon = "Ability_Rune_SwornAegis",
      keywords = "paladin protection tank holy shield avenger's shield block blessing of sanctuary burden oath " ..
          "aegis ward bodyguard party sworn shelter",
      slots = { "Burden", "Aegis", "Vow" },
      builtFrom = "The damage you take, and take for your party",
      spentWith = "Avenger's Shield (the Aegis Wards)",
      resource = "Burden, up to your maximum health",
      core = "While Holy Shield is on you, the Oath moves 10% of the damage each party member within 30 yards takes " ..
          "onto you. Damage you take fills your Burden, up to your maximum health: 25% of what your current target " ..
          "deals you, 3% of what other enemies deal you, and all of what you take for your party. Avenger's Shield " ..
          "releases it: 10% of the Burden as Holy damage to each enemy it hits, then an Aegis Ward (a 15 sec " ..
          "shield, added to any left) on you worth 150% of the Burden and on each party member within 30 yards " ..
          "worth 7.5%. Each Holy Shield charge you spend by blocking takes 1 sec off Avenger's Shield's cooldown. " ..
          "The party member who sent you the most damage through the Oath since your last Avenger's Shield is " ..
          "Sworn: their next Aegis Ward is twice as large. Raising Holy Shield adds 3% of your maximum health to " ..
          "the Burden, plus 1% for each enemy attacking you (up to 3).",
      loop = "Keep Holy Shield up and take the hits, then throw Avenger's Shield to turn the Burden into shields.",
      mods = {
        { name = "Heavy Oath",
          text = "The Oath moves 15% of your party's damage onto you instead of 10%, and that damage fills the " ..
              "Burden with 125% of its amount." },
        { name = "Martyr's Resolve",
          text = "The Burden gathers 33% of what your target deals you instead of 25%." },
        { name = "Shield of Grace",
          text = "Each attack you block while Holy Shield is up adds 0.5% of your maximum health to the Burden." },
        { name = "Many Hands",
          text = "Every 2 sec, each enemy other than your target that is attacking you adds 0.5% of your maximum " ..
              "health to the Burden (2% per tick at most)." },
        { name = "Returning Burden",
          text = "After Avenger's Shield releases the Burden, it starts again with 2% of your maximum health for " ..
              "each enemy the shield hit (6% at most)." },
        { name = "Lasting Aegis",
          text = "Aegis Wards last 22 sec instead of 15 and absorb 5% more." },
        { name = "Bulwark of Faith",
          text = "Your own Aegis Ward is 7% larger; your party's are half as large." },
        { name = "Shared Aegis",
          text = "Your party's Aegis Wards are twice as large (15% of the Burden each)." },
        { name = "Renewed Aegis",
          text = "Each attack you block while Holy Shield is up adds 1% of your maximum health to your own Aegis " ..
              "Ward while it holds, at most once every 1 sec." },
        { name = "Avenger's Return",
          text = "Avenger's Shield also hits every other enemy near its target, and its Burden damage is 60% higher." },
        { name = "Oathbound",
          text = "Your Sworn ally's Aegis Ward is three times as large instead of twice, and while it holds they " ..
              "take 10% less damage." },
        { name = "Vow of Shelter",
          text = "When a party member within 30 yards drops below 35% health, the Oath moves 30% of their damage " ..
              "onto you for 6 sec, even without Holy Shield. Once every 30 sec for each ally." },
        { name = "Humbling Aegis",
          text = "Enemies Avenger's Shield hits deal you 8% less damage for 6 sec, 12% if it released a Burden " ..
              "worth 20% of your maximum health or more." },
        { name = "Sanctified Oath",
          text = "Damage the Oath moves onto you is 35% lower; the Burden still gathers the full amount." },
        { name = "Unbroken Vow",
          text = "When your own Aegis Ward is used up, you are healed for 9% of your maximum health." },
      },
      builds = {
        { name = "The Shieldwall", mods = { "Martyr's Resolve", "Bulwark of Faith", "Humbling Aegis" },
          text = "Gather Burden from your target's hits and keep most of the shield for yourself." },
        { name = "The Bodyguard", mods = { "Heavy Oath", "Shared Aegis", "Vow of Shelter" },
          text = "Take more of your party's damage and give them bigger shields in return." },
        { name = "The Avenger", mods = { "Many Hands", "Avenger's Return", "Humbling Aegis" },
          text = "Hold a whole group on you and throw Avenger's Shield to hit more of them with the Burden." },
      },
    },
    { id = 61,
      name = "Rune of the Ashen Pyre",
      role = "Ranged DPS (Warlock, Destruction)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_AshenPyre",
      keywords = "warlock destruction fire immolate incinerate shadow bolt conflagrate chaos bolt soul fire " ..
          "shadowburn rain of fire pyre cinders collapse ash",
      slots = { "Kindling", "Collapse", "Ash" },
      builtFrom = "Incinerate on your Immolate target",
      spentWith = "Conflagrate",
      resource = "Cinders, up to 5",
      core = "Immolate raises a Pyre on its target that lasts as long as your Immolate does. Only one Pyre burns at " ..
          "a time: Immolate on another enemy moves it there, Cinders and all. Each Incinerate or Shadow Bolt that " ..
          "hits the Pyre's enemy adds a Cinder (up to 5); Chaos Bolt adds 2 and Soul Fire 3. Every 2 sec the Pyre " ..
          "burns its enemy for 5% of your Fire spell power for each Cinder, as Fire damage. Conflagrate on the " ..
          "Pyre's enemy collapses the Pyre: 50% of your Fire spell power plus 40% for each Cinder (250% at 5) as " ..
          "Fire damage to it, and 30% of that to every other enemy within 8 yards. The Cinders are spent, and " ..
          "Conflagrate no longer uses up that Immolate. Shadowburn on the Pyre's enemy collapses it too, at 70% " ..
          "strength.",
      loop = "Immolate, three or four Incinerates, then Conflagrate; Chaos Bolt when it is ready.",
      mods = {
        { name = "Dry Tinder",
          text = "A critical Incinerate or Shadow Bolt on the Pyre's enemy adds 2 Cinders instead of 1." },
        { name = "Deep Pyre",
          text = "The Pyre holds up to 8 Cinders instead of 5." },
        { name = "Fanned Flames",
          text = "Each time the Pyre burns, it has a 20% chance to add a Cinder." },
        { name = "Smoldering Brand",
          text = "Each time your Immolate deals its damage over time to the Pyre's enemy, it adds a Cinder." },
        { name = "Roaring Pyre",
          text = "While the Pyre holds 4 or more Cinders, its burn deals twice as much." },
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
          text = "A collapse rains ash where the Pyre's enemy stood for 6 sec: each second, every enemy within " ..
              "8 yards takes 10% of your Fire spell power as Fire damage." },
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
        { name = "The Chaos Pyre", mods = { "Roaring Pyre", "Chaos Collapse", "Soul Ash" },
          text = "Keep the Pyre full and roaring: Chaos Bolt collapses it without spending its Cinders." },
      },
    },
    { id = 62,
      name = "Rune of the Silver Aegis",
      role = "Healer (Priest, Discipline)",
      roles = { "HEALER" },
      icon = "Ability_Rune_SilverAegis",
      keywords = "priest discipline healer absorb shield power word shield penance weakened soul ward vigil nova " ..
          "silver aegis",
      slots = { "Ward", "Vigil", "Penance" },
      builtFrom = "Your shields breaking",
      spentWith = "Penance",
      resource = "Vigils, up to 10",
      core = "Power Word: Shield also gives its target a Silver Ward: an extra shield absorbing 120% of your spell " ..
          "power for 15 sec. A new Ward adds to what is left of the old one, but one Ward never holds more than " ..
          "400% of your spell power. Each of your Power Word: Shields and Silver Wards that breaks gives you a " ..
          "Vigil (up to 10). When your Penance on an ally ends, it spends every Vigil in a Silver Nova: that ally " ..
          "and the 4 allies nearest it each gain a Silver Ward of 50% of your spell power for each Vigil. The " ..
          "Nova's Wards give no Vigils. Each bolt of your Penance on an ally gives it a Silver Ward of 20% of your " ..
          "spell power (these give no Vigils). Once every 60 sec, Power Word: Shield on an ally below 35% health " ..
          "fills your Vigils to 10 and gives a Ward of 300%. Penance on an ally with a Silver Ward makes it last " ..
          "15 sec longer.",
      loop = "Shield anyone without Weakened Soul, save a Shield for an ally in danger, and Penance the tank.",
      mods = {
        { name = "Tempered Ward",
          text = "Every Silver Ward you give absorbs 40% more (still 400% of your spell power at most)." },
        { name = "Hallowed Ward",
          text = "A Silver Ward that breaks heals its ally for 30% of what it held." },
        { name = "Layered Ward",
          text = "Power Word: Shield on an ally who still has a Silver Ward gives a Ward 50% stronger." },
        { name = "Shared Ward",
          text = "Power Word: Shield also gives a Silver Ward of 30% of your spell power to the most injured ally " ..
              "within 15 yards of its target." },
        { name = "Passing Ward",
          text = "When one of your Silver Wards breaks, the nearest ally within 15 yards without a Ward gains one " ..
              "of 40% of your spell power (not from the Nova's Wards, and this Ward does not pass on)." },
        { name = "Steadfast Vigil",
          text = "Your Power Word: Shields and Silver Wards also give a Vigil once they have absorbed half their " ..
              "amount (not the Nova's Wards)." },
        { name = "Deep Vigil",
          text = "The Silver Nova's Wards are 4% stronger for each Vigil it spends (40% at 10)." },
        { name = "Echoing Vigil",
          text = "The Silver Nova's Wards give half a Vigil each when they break." },
        { name = "Penitent Vigil",
          text = "Each bolt of your Penance on an ally gives you a Vigil before the Nova spends them." },
        { name = "Last Vigil",
          text = "The Power Word: Shield that fills your Vigils works once every 30 sec instead of 60, and on " ..
              "allies below 50% health instead of 35%." },
        { name = "Radiant Penance",
          text = "The Silver Nova's Wards are 30% stronger." },
        { name = "Swift Penance",
          text = "Penance's cooldown is 4 sec shorter (8 sec instead of 12)." },
        { name = "Mending Penance",
          text = "The Silver Nova also heals each ally it shields for 25% of the Ward it gives." },
        { name = "Heart of the Nova",
          text = "The Silver Nova gives its Penance target a Ward of 100% of your spell power for each Vigil " ..
              "instead of 50% (400% at most)." },
        { name = "Wide Nova",
          text = "The Silver Nova reaches the 6 allies nearest its target instead of 4." },
      },
      builds = {
        { name = "The Bulwark", mods = { "Tempered Ward", "Steadfast Vigil", "Radiant Penance" },
          text = "Thicker Wards, Vigils from half-broken shields, and a stronger Nova from Penance." },
        { name = "The Mending Choir", mods = { "Passing Ward", "Penitent Vigil", "Mending Penance" },
          text = "Broken Wards pass on, Penance's bolts light Vigils, and the Nova heals as it shields." },
        { name = "The Tank's Wall", mods = { "Layered Ward", "Steadfast Vigil", "Heart of the Nova" },
          text = "Stack Wards on one ally and pour the Nova's heart into your Penance target." },
      },
    },
    { id = 64,
      name = "Rune of the Soul Reliquary",
      role = "Tank (Demon Hunter, Vengeance)",
      roles = { "TANK" },
      icon = "Ability_Rune_SoulReliquary",
      keywords = "demon hunter vengeance tank shear soul cleave immolation aura demon spikes spirit bomb soul " ..
          "barrier soul fragments heal reliquary shroud",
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
        { name = "Death Harvest",
          text = "An enemy that dies within 3 sec of your Shear or Immolation Aura hitting it shatters 2 " ..
              "fragments." },
        { name = "Rekindled Souls",
          text = "After Spirit Bomb explodes, each enemy it hit shatters a fragment (3 at most)." },
        { name = "Thorned Harvest",
          text = "Raising Demon Spikes shatters a fragment from each enemy attacking you (3 at most) after it " ..
              "consumes its own." },
        { name = "Deep Reliquary",
          text = "Up to 15 fragments circle you instead of 10." },
        { name = "Ripened Souls",
          text = "A fragment that has circled you for 4 sec or more heals 30% more when consumed." },
        { name = "Soul Ward",
          text = "While 4 or more fragments circle you, you take 5% less damage." },
        { name = "Full Reliquary",
          text = "While 8 or more fragments circle you, fragments heal 35% more and each Shear shatters one more." },
        { name = "Soul Shroud",
          text = "When you drop below 30% health, every fragment you hold is consumed into an absorb shield of 9% " ..
              "of your maximum health each, lasting 10 sec. Once every 60 sec." },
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
        { name = "The Spiked Wall", mods = { "Thorned Harvest", "Soul Ward", "Spiked Feast" },
          text = "Raise Demon Spikes to harvest the enemies on you, take less damage while you hold 4, and heal " ..
              "through Demon Spikes." },
      },
    },
    { id = 88,
      name = "Rune of the Infernal Bastion",
      role = "Tank (Demon Hunter, Vengeance)",
      roles = { "TANK" },
      icon = "Ability_Rune_InfernalBastion",
      keywords = "demon hunter vengeance tank immolation aura fiery brand embers brand fire parry dodge " ..
          "spreading wall bastion",
      slots = { "Kindling", "Brand", "Bastion" },
      builtFrom = "Enemy melee attacks during Immolation Aura (Embers)",
      spentWith = "Fiery Brand (every Ember)",
      resource = "Embers, up to 10",
      core = "While Immolation Aura burns, each melee attack an enemy lands on you, or that you dodge or parry, " ..
          "adds an Ember, up to 10. Embers last 20 sec, renewed each time you gain one, and each makes you take 2% " ..
          "less damage. Fiery Brand spends every Ember: it brands its target and one more enemy within 8 yards for " ..
          "every 2 Embers. Branded enemies deal you 30% less damage and burn for 4% of your attack power as Fire " ..
          "damage every second for each Ember spent, for 10 sec. When a branded enemy dies, its brand leaps with " ..
          "the time it had left to the nearest unbranded enemy within 10 yards. With no Embers, Fiery Brand works " ..
          "as usual. Each melee attack a branded enemy lands on you adds an Ember, even without Immolation Aura. " ..
          "Casting Immolation Aura adds an Ember for each enemy within 8 yards of you (3 at most).",
      loop = "Keep Immolation Aura up while the pack hits you to stack Embers, then Fiery Brand to brand the pack " ..
          "and turn its blows aside.",
      mods = {
        { name = "Stoked Aura",
          text = "Immolation Aura lasts 3 sec longer." },
        { name = "Banked Coals",
          text = "You hold up to 13 Embers instead of 10." },
        { name = "Searing Skin",
          text = "Each Ember you gain burns the enemy that gave it for 6% of your attack power as Fire damage." },
        { name = "Fanned Embers",
          text = "While Immolation Aura burns, each attack you dodge or parry adds 2 Embers instead of 1." },
        { name = "Smoldering Coals",
          text = "Your Embers last 30 sec instead of 20, and Immolation Aura's last burn adds an Ember for each " ..
              "enemy it burns (3 at most)." },
        { name = "Wide Brand",
          text = "Fiery Brand brands one more enemy for every Ember instead of every 2." },
        { name = "Searing Brand",
          text = "Your brands burn 50% harder." },
        { name = "Brand of Ruin",
          text = "Branded enemies take 10% more damage from you." },
        { name = "Spreading Brand",
          text = "Every 3 sec, each of your brands spreads to one unbranded enemy within 5 yards of its enemy, for " ..
              "3 sec at the Embers it was spent with." },
        { name = "Aura Brand",
          text = "Casting Immolation Aura brands every enemy within 8 yards for 4 sec at your current Embers, " ..
              "without spending them." },
        { name = "Molten Bulwark",
          text = "Fiery Brand also shields you for 6% of your maximum health for each Ember it spends, for 8 sec." },
        { name = "Cauterize",
          text = "Fiery Brand also heals you for 4.5% of your maximum health for each Ember it spends." },
        { name = "Smoldering Retreat",
          text = "Fiery Brand keeps 5 of the Embers it spends." },
        { name = "Brand Wall",
          text = "You take 3% less damage for each branded enemy within 10 yards of you (12% at most)." },
        { name = "Blazing Bastion",
          text = "While Immolation Aura burns, Embers stack up to 15 and each makes you take 2.5% less damage." },
      },
      builds = {
        { name = "The Pyre", mods = { "Banked Coals", "Wide Brand", "Molten Bulwark" },
          text = "Big packs: brand them all and wear the shield." },
        { name = "The Brandkeeper", mods = { "Searing Skin", "Searing Brand", "Smoldering Retreat" },
          text = "More damage: burning skin, hot brands, always some Embers left." },
        { name = "The Furnace Demon", mods = { "Fanned Embers", "Brand of Ruin", "Blazing Bastion" },
          text = "Keep Immolation Aura burning for fifteen Embers and a crushing brand." },
      },
    },
    { id = 65,
      name = "Rune of the Thousand Whispers",
      role = "Ranged DPS (Priest, Shadow)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_ThousandWhispers",
      keywords = "priest shadow shadow word: pain mind sear mind blast mind flay shadow word: death whispers " ..
          "psychic tide shatter break madness contagion aoe thousand whispers echoing pain deep flay",
      slots = { "Whispers", "Tide", "Madness" },
      builtFrom = "Shadow Word: Pain, Mind Flay and Mind Sear ticks",
      spentWith = "Breaks, Mind Blast and Shadow Word: Death",
      resource = "Whispers, up to 10 an enemy",
      core = "Each tick of your Shadow Word: Pain, Mind Flay or Mind Sear adds a Whisper to the enemy it hits " ..
          "(Mind Sear also puts your Shadow Word: Pain on those without it). Each Whisper makes that enemy take 3% " ..
          "more of your Shadow damage. At 10 Whispers its mind Breaks: Psychic Shatter deals 125% of your Shadow " ..
          "spell power to it and 10% of that to every other enemy within 10 yards, its Whispers are spent, and 3 " ..
          "Whispers leap to each enemy within 10 yards (which can Break them in turn). A Broken mind cannot Break " ..
          "again for 12 sec. Mind Blast unleashes a Psychic Tide: every enemy within 10 yards of its target takes " ..
          "6% of your Shadow spell power for each Whisper on it (its target double), then gains 3 Whispers. Shadow " ..
          "Word: Death speaks the Final Whisper: every Whisper on its target is spent for 35% of your Shadow spell " ..
          "power each. " ..
          "Opener: after 3 sec out of combat, the first Whispers you add in the next pull add 8 instead. An " ..
          "opener not used in the first 15 sec of the pull is lost.",
      loop = "Shadow Word: Pain and Mind Flay on your target (Mind Sear into packs), Mind Blast on cooldown to " ..
          "spread Whispers and set off chains of Breaks, Shadow Word: Death on a heavily whispered target.",
      mods = {
        { name = "Restless Whispers",
          text = "Up to 15 Whispers gather on an enemy and it Breaks at 15 instead of 10. Psychic Shatter deals 20% " ..
              "more damage." },
        { name = "Echoing Pain",
          text = "Each tick of your Shadow Word: Pain also adds a Whisper to one other enemy within 10 yards of its " ..
              "target, preferring one without your Shadow Word: Pain." },
        { name = "Deep Flay",
          text = "Each tick of your Mind Flay adds 2 Whispers instead of 1 and deals 15% more damage." },
        { name = "Searing Whispers",
          text = "Each Mind Sear tick also hits the enemy you channel it on for half that tick's damage, and adds a " ..
              "Whisper to it." },
        { name = "Insidious Whispers",
          text = "Each Whisper makes its enemy take 4% more of your Shadow damage instead of 3%." },
        { name = "Crashing Tide",
          text = "The Psychic Tide deals 30% more damage." },
        { name = "Rising Tide",
          text = "Each enemy the Tide hits takes 0.5 sec off Mind Blast's cooldown, up to 2.5 sec per Tide." },
        { name = "Tide of Pain",
          text = "The Tide puts a fresh Shadow Word: Pain on every enemy it reaches and adds 5 Whispers instead " ..
              "of 3." },
        { name = "Undertow",
          text = "Enemies the Tide reaches take 10% more Shadow damage from you for 8 sec." },
        { name = "Wide Tide",
          text = "The Tide reaches enemies within 20 yards of its target instead of 10." },
        { name = "Contagion",
          text = "A Break sends 5 Whispers leaping to each enemy within 15 yards instead of 3 within 10." },
        { name = "Lingering Madness",
          text = "Every enemy Psychic Shatter hits takes 40% of that damage again as Shadow damage over 6 sec." },
        { name = "Shadowy Apparitions",
          text = "Each Break looses 3 Shadowy Apparitions at enemies within 20 yards, each dealing 30% of your " ..
              "Shadow spell power." },
        { name = "Deathly Silence",
          text = "The Final Whisper deals 50% more damage, and on a target with 10 or more Whispers it also Breaks " ..
              "its mind." },
        { name = "Echoing Madness",
          text = "2 sec after a Break, Psychic Shatter hits each enemy it hit again for 30% of its damage." },
      },
      builds = {
        { name = "The Contagion", mods = { "Restless Whispers", "Undertow", "Contagion" },
          text = "Bigger Breaks that throw 5 Whispers at everything nearby, chaining through the whole pack." },
        { name = "The Silence", mods = { "Insidious Whispers", "Undertow", "Deathly Silence" },
          text = "Single target: every Whisper hurts more, and Shadow Word: Death cashes them in and Breaks the " ..
              "mind." },
        { name = "The Echoing Mind", mods = { "Echoing Pain", "Crashing Tide", "Echoing Madness" },
          text = "Shadow Word: Pain whispers to its neighbours, the Tide hits harder, and every Break strikes twice." },
      },
    },
    { id = 66,
      name = "Rune of the Seraphic Form",
      role = "Healer (Priest / Druid)",
      roles = { "HEALER" },
      icon = "Ability_Rune_SeraphicForm",
      keywords = "priest druid holy restoration healer seraph wings guardian spirit tree of life crit radiance " ..
          "flare seraphic form afterglow blessing",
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
        { name = "Radiant Surge",
          text = "Your critical heals on an ally below 50% health give 2 Radiance instead of 1." },
        { name = "Afterglow",
          text = "Each critical heal also heals its target for 20% of it again over 6 sec. These ticks can be " ..
              "critical, and each critical tick gives half a Radiance." },
        { name = "Gathering Feathers",
          text = "Every 3 allies Wings of the Light heals give you a Radiance." },
        { name = "Ascending Light",
          text = "Every 8 sec in combat, your next heal is a critical heal and gives 2 Radiance instead of 1." },
        { name = "Wide Wings",
          text = "Wings of the Light comes with every critical heal instead of half of them, and reaches up to 4 " ..
              "allies instead of 3." },
        { name = "Guardian's Grace",
          text = "Guardian's Blessing heals for 120% of the critical heal instead of 90%. On an ally below 35% " ..
              "health it also shields them for 30% of it for 6 sec." },
        { name = "Blessed Echo",
          text = "Guardian's Blessing also heals its ally for 40% of its heal again over 6 sec." },
        { name = "Sheltering Wings",
          text = "Wings of the Light heals allies below 50% health for 90% of the critical heal instead of 30%." },
        { name = "Radiant Presence",
          text = "Divine Presence heals every 3 sec instead of 5, and its heals can be critical (50% more); every " ..
              "two critical heals give a Radiance." },
        { name = "Blinding Flare",
          text = "Seraphic Flare heals 40% more." },
        { name = "Ascension",
          text = "Seraphic Flare's chance to be a critical heal is your Holy critical chance plus 50%." },
        { name = "Guardian Flare",
          text = "Each ally Seraphic Flare heals receives 40% more of your healing for 10 sec, and each Flare " ..
              "takes 10 sec off Guardian Seraph's 5 min wait." },
        { name = "Lingering Flare",
          text = "Each ally Seraphic Flare heals is healed again for 30% of it over 9 sec." },
        { name = "Radiant Cascade",
          text = "Seraphic Flare gives back 1 Radiance for each ally it heals who is below 50% health." },
      },
      builds = {
        { name = "The Seraph", mods = { "Searing Halo", "Wide Wings", "Ascension" },
          text = "More critical heals, Wings of the Light on every one, and a Seraphic Flare that is often " ..
              "critical." },
        { name = "The Grove Angel", mods = { "Afterglow", "Blessed Echo", "Lingering Flare" },
          text = "Every critical heal, Blessing and Flare lingers as a heal over time, and the Afterglow's own " ..
              "critical ticks build Radiance." },
        { name = "The Ancestral Guardian", mods = { "Radiant Surge", "Guardian's Grace", "Guardian Flare" },
          text = "Save allies in danger for double Radiance, Guardian's Blessing heals and shields them, and each " ..
              "Flare brings Guardian Seraph back sooner." },
      },
    },
    { id = 82,
      name = "Rune of the Spirit Triad",
      role = "Melee DPS (Monk, Windwalker)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_SpiritTriad",
      keywords = "monk windwalker spirit triad fire storm earth fists of fury spinning crane kick whirling dragon " ..
          "punch echo aoe pack nature",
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
          "yards of you; it can critically strike.",
      loop = "Use Fists of Fury, Spinning Crane Kick and Whirling Dragon Punch in turn; the third spirit sets off " ..
          "the Triad.",
      mods = {
        { name = "Lasting Spirits",
          text = "Your spirits stay 20 sec instead of 15." },
        { name = "Spirit Tether",
          text = "Calling a spirit that is already at your side renews every spirit at your side to full time." },
        { name = "Earthen Fists",
          text = "A Fists of Fury that runs its full channel also calls the Earth spirit." },
        { name = "Dragon's Summons",
          text = "Whirling Dragon Punch calls all three spirits at once and sets off a Triad. This can happen once " ..
              "every 60 sec." },
        { name = "Crane's Call",
          text = "Spinning Crane Kick that hits 3 or more enemies also calls one spirit that is away: the Fire " ..
              "spirit first, else the Earth spirit. This can happen once every 10 sec." },
        { name = "Fierce Spirits",
          text = "Your spirits' echoes deal 30% more." },
        { name = "Burning Spirit",
          text = "Each Fire spirit echo also burns its enemy for 50% of the echo's damage over 6 sec." },
        { name = "Resounding Echo",
          text = "While all three spirits are at your side, each echo also strikes up to 2 other enemies within 8 " ..
              "yards for half its damage." },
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
        { name = "Triad Renewal",
          text = "Each Triad renews your spirits to full time, and your next Spinning Crane Kick within 10 sec " ..
              "deals 50% more." },
        { name = "Triad Echo",
          text = "3 sec after a Triad, it bursts again for half its damage." },
      },
      builds = {
        { name = "The Gathering", mods = { "Dragon's Summons", "Fierce Spirits", "Greater Triad" },
          text = "Whirling Dragon Punch calls every spirit at once, with stronger echoes and a stronger Triad." },
        { name = "The Crane", mods = { "Crane's Call", "Raging Storm", "Triad Renewal" },
          text = "Spinning Crane Kick into a pack calls two spirits, and each Triad empowers the next spin." },
        { name = "The Resounding Hand", mods = { "Spirit Tether", "Resounding Echo", "Triad Harmony" },
          text = "Keep all three spirits at your side: every echo spreads to the pack, and each Triad makes every " ..
              "echo stronger for 8 sec." },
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
      keywords = "shaman elemental fire nature flame shock lava burst chain lightning lightning bolt magma heart " ..
          "eruption lava pool opener aoe",
      slots = { "Overload", "Eruption", "Pool" },
      builtFrom = "Chain Lightning and Lightning Bolt on Flame Shocked enemies",
      spentWith = "Lava Burst",
      resource = "Magma, up to 10",
      core = "Each enemy your Chain Lightning or Lightning Bolt hits while it burns with your Flame Shock adds a " ..
          "Magma to your Heart (up to 10; they fade 30 sec after the last one was added). Lava Burst on an enemy " ..
          "burning with your Flame Shock spends all your Magma in an eruption: 40% of your Fire spell power plus " ..
          "18% per Magma as Fire damage to its target and every other enemy within 8 yards, which also catches " ..
          "your Flame Shock. The eruption leaves a Lava Pool there for 8 sec: every second it deals 5% of your Fire " ..
          "spell power as Fire damage to every enemy within 8 yards of it and puts your Flame Shock on those " ..
          "without it. Opener: after 3 sec out of combat, your Heart fills to 10 Magma; if you do not erupt it in " ..
          "the first 15 sec of the pull, it is lost.",
      loop = "Flame Shock, then Chain Lightning or Lightning Bolt to fill the Heart, then Lava Burst to erupt it.",
      mods = {
        { name = "Overcharge",
          text = "A critical Chain Lightning or Lightning Bolt hit on a Flame Shocked enemy adds 3 Magma instead of " ..
              "1." },
        { name = "Smoldering Core",
          text = "Your Flame Shock adds a Magma each time it deals its damage over time, at most once a second." },
        { name = "Chain Reaction",
          text = "A Chain Lightning that hits 3 or more enemies burning with your Flame Shock adds 2 more Magma." },
        { name = "Kindled Heart",
          text = "Flame Shock fills the Heart to 10 Magma. This can happen once every 45 sec." },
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
          text = "While your Lava Pool lasts, Chain Lightning jumps to every enemy in its reach." },
        { name = "Heartfire Pool",
          text = "Every 2 sec, if your Lava Pool burned 2 or more enemies that second, it adds a Magma." },
      },
      builds = {
        { name = "The Caldera", mods = { "Smoldering Core", "Aftershock", "Heartfire Pool" },
          text = "Flame Shock and the Lava Pool keep adding Magma, and every eruption strikes twice." },
        { name = "The Forge", mods = { "Kindled Heart", "Molten Core", "Searing Pool" },
          text = "Flame Shock fills the Heart, the eruption hits Lava Burst's target hardest, and the pool burns " ..
              "twice as hard." },
        { name = "The Storm Heart", mods = { "Chain Reaction", "Surging Magma", "Conductive Pool" },
          text = "Chain Lightning through a shocked pack fills the Heart fast, eruptions make your lightning " ..
              "instant, and Chain Lightning reaches more enemies near the pool." },
      },
    },
    { id = 74,
      name = "Rune of the Infernal Legion",
      role = "Ranged DPS (Warlock, Demonology)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_InfernalLegion",
      keywords = "warlock demonology demons imps felguard legion pet shadow bolt incinerate soul fire implosion " ..
          "wild imp fel firebolt opener",
      slots = { "Summoning", "Command", "Pact" },
      builtFrom = "Shadow Bolt and Incinerate",
      spentWith = "Soul Fire",
      resource = "Wild Imps, up to 6",
      core = "Each Shadow Bolt or Incinerate that hits calls a Wild Imp beside its target for 15 sec (up to 6 at " ..
          "once; a new one sends the oldest home). Every 2 sec each imp hurls a Fel Firebolt at your current target " ..
          "(within 40 yards; otherwise at the enemy it was called to) for 11% of your Fire spell power as Fire " ..
          "damage. Soul Fire's cast is 1 sec faster for each imp out (5 sec at most). When Soul Fire lands, every " ..
          "imp implodes on its target: each deals 55% of your Fire spell power as Fire damage to it and 35% of that " ..
          "to every other enemy within 8 yards, and the imps are gone. Opener: after 3 sec out of combat, the " ..
          "first Wild Imps you call in the next pull bring 4 more. An opener not used in the first 15 sec of the " ..
          "pull is lost.",
      loop = "Shadow Bolt or Incinerate four or five times, then a quick Soul Fire to implode the imps.",
      mods = {
        { name = "Twin Summons",
          text = "A critical Shadow Bolt or Incinerate calls 1 more imp." },
        { name = "Brood Call",
          text = "Every 3rd Shadow Bolt or Incinerate that hits calls 1 more imp." },
        { name = "Legion's Reach",
          text = "Your imps stay 20 sec instead of 15, and up to 8 can be out instead of 6." },
        { name = "Felguard Vanguard",
          text = "Every 4th imp you call brings a Felguard for 12 sec: every 2 sec it strikes its enemy and the 2 " ..
              "nearest enemies within 5 yards for 22% of your Fire spell power." },
        { name = "Culling Brood",
          text = "A Shadow Bolt or Incinerate that hits an enemy below 35% health calls 2 imps instead of 1." },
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
        { name = "Seared Mark",
          text = "Each Incinerate that hits marks its target for 8 sec: your imps' Fel Firebolts deal 25% more to " ..
              "it." },
        { name = "Frenzied Imps",
          text = "Your imps hurl a Fel Firebolt every 1.5 sec instead of 2." },
        { name = "Fel Frenzy",
          text = "When your 6th imp is out at once, for 6 sec your imps and Felguards attack twice as fast. This " ..
              "can happen once every 30 sec." },
      },
      builds = {
        { name = "The Warband", mods = { "Felguard Vanguard", "Felguard's Arrival", "Fel Frenzy" },
          text = "Felguards fight beside your imps all fight long: from every 4th imp and from big implosions, " ..
              "and a full legion frenzies." },
        { name = "The Brood", mods = { "Brood Call", "Violent Implosion", "Demonic Pact" },
          text = "Every third bolt calls an extra imp, each implosion hits harder, and every imp out raises your " ..
              "damage." },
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
      keywords = "priest holy smite holy fire penance penitent flame fervor absolution litany opener light",
      slots = { "Fervor", "Absolution", "Radiance" },
      builtFrom = "Smite on your Holy Fire target",
      spentWith = "Holy Fire",
      resource = "Fervor, up to 5",
      core = "Holy Fire lights the Penitent Flame on its target for 12 sec. Only one enemy can be Penitent: Holy " ..
          "Fire on another enemy moves the Flame there, and its Fervor is lost. Each Smite that hits the Penitent " ..
          "enemy adds a Fervor (up to 5) and renews the Flame to 12 sec; each Penance bolt that hits it adds a " ..
          "Fervor too. Every second the Flame deals 4% of your Holy spell power, plus 4% per Fervor, as Holy " ..
          "damage. Holy Fire on the Penitent enemy absolves it before lighting a fresh Flame: 50% of your Holy " ..
          "spell power plus 40% per Fervor as Holy damage to it, and 25% of that to every other enemy within 8 " ..
          "yards. The Fervor is spent. " ..
          "Opener: after 3 sec out of combat, your first Holy Fire of the next pull lights the Flame at full " ..
          "Fervor and absolves at once, keeping the Fervor. An opener not used in the first 15 sec of the " ..
          "pull is lost.",
      loop = "Holy Fire, then Smite four or five times on the same enemy, then Holy Fire again.",
      mods = {
        { name = "Zealous Fire",
          text = "A critical Smite on the Penitent enemy adds 2 Fervor instead of 1." },
        { name = "Deep Penitence",
          text = "The Flame holds up to 8 Fervor instead of 5." },
        { name = "Penitent's Litany",
          text = "A Penance channel on the Penitent enemy that runs its full length adds 2 more Fervor when it " ..
              "ends." },
        { name = "Consuming Flame",
          text = "Each time the Flame's burn critically strikes, it adds a Fervor." },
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
        { name = "The Penitent", mods = { "Penitent's Litany", "Lashing Penance", "Martyr's Mark" },
          text = "For priests with Penance: each full Penance adds Fervor and an extra absolution, and a mark for " ..
              "more Holy damage." },
      },
    },
    { id = 79,
      name = "Rune of the Soul Harvest",
      role = "Ranged DPS (Warlock, Affliction)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_SoulHarvest",
      keywords = "warlock affliction corruption unstable affliction drain soul soul fragments harvest reap shadow " ..
          "twin siphon flood trance",
      slots = { "Harvest", "Reaping", "Soulbound" },
      builtFrom = "Your Corruption and Unstable Affliction ticking",
      spentWith = "Drain Soul",
      resource = "Soul Fragments, up to 10",
      core = "Each tick of your Corruption or Unstable Affliction (each time it deals its damage over time), on any " ..
          "enemy, harvests a Soul Fragment: a wisp flies from the enemy to you. You hold up to 10; they fade if you " ..
          "gain or spend none for 30 sec. Each tick of your Drain Soul reaps up to 4 of them in a Soul Reap on " ..
          "Drain Soul's target: 31% of your Shadow spell power per Fragment as Shadow damage, and 15% of that to " ..
          "every other enemy within 8 yards of it. " ..
          "Opener: after 3 sec out of combat, your Soul Fragments fill to 10.",
      loop = "Keep Corruption and Unstable Affliction up, then channel Drain Soul; stop it to renew a fading spell.",
      mods = {
        { name = "Bountiful Harvest",
          text = "Each tick of your Corruption harvests 2 Fragments instead of 1." },
        { name = "Twin Afflictions",
          text = "A tick on an enemy that has both your Corruption and your Unstable Affliction harvests 1 more " ..
              "Fragment, at most once every 3 sec for each enemy." },
        { name = "Soul Siphon",
          text = "Each tick of your Drain Soul harvests 1 Fragment after it reaps." },
        { name = "Unstable Harvest",
          text = "Each tick of your Unstable Affliction harvests 2 Fragments instead of 1." },
        { name = "Wailing Harvest",
          text = "A critical tick of your Corruption or Unstable Affliction harvests 3 Fragments instead of 1." },
        { name = "Ravenous Reaping",
          text = "Your Soul Reaps deal 30% more." },
        { name = "Soul Rend",
          text = "Your Soul Reaps hit the other enemies for 45% of their damage instead of 15%." },
        { name = "Final Harvest",
          text = "Your Soul Reaps deal twice as much to an enemy below 35% health." },
        { name = "Soul Flood",
          text = "While you hold 10 Fragments, your next Drain Soul tick reaps all 10 instead of up to 4, each 30% " ..
              "stronger." },
        { name = "Corrupting Reap",
          text = "Casting Corruption or Unstable Affliction on an enemy reaps up to 2 Fragments on it." },
        { name = "Gathered Souls",
          text = "Each Fragment you reap raises your Shadow damage by 1% for 12 sec, up to 10%." },
        { name = "Soul Echo",
          text = "Each Soul Reap hits its target again 2 sec later for 35% of its damage." },
        { name = "Wailing Souls",
          text = "Every 5th Fragment you reap makes the souls wail: 30% of your Shadow spell power as Shadow damage " ..
              "to every enemy within 10 yards of the target." },
        { name = "Tormented Souls",
          text = "Each Soul Reap's target also burns for 30% of the reap's damage over 6 sec." },
        { name = "Soul Trance",
          text = "Every 4 Fragments you reap make your next Unstable Affliction within 15 sec instant, and its " ..
              "ticks deal 30% more." },
      },
      builds = {
        { name = "The Reaper", mods = { "Bountiful Harvest", "Final Harvest", "Soul Echo" },
          text = "Corruption harvests twice as fast, every reap hits again 2 sec later, and reaps double on " ..
              "low-health enemies." },
        { name = "The Wailing Field", mods = { "Bountiful Harvest", "Soul Rend", "Wailing Souls" },
          text = "Corruption harvests twice as fast, and every reap and wail tears through the whole pack." },
        { name = "The Twin Curse", mods = { "Twin Afflictions", "Ravenous Reaping", "Tormented Souls" },
          text = "Enemies under both afflictions harvest more, and every reap hits harder and leaves its target " ..
              "burning." },
      },
    },
    { id = 80,
      name = "Rune of the Fel Barrage",
      role = "Melee DPS (Demon Hunter, Havoc)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_FelBarrage",
      keywords = "demon hunter havoc chaos strike blade dance eye beam fel barrage fel glaive bolt overcharge " ..
          "storm cleave chaos cleave sweeping strikes blade flurry splitting gaze afterglow shadow artillery aoe",
      slots = { "Glaives", "Barrage", "Overcharge" },
      builtFrom = "Chaos Strike, Blade Dance",
      spentWith = "Eye Beam",
      resource = "Fel Glaives, up to 4 an enemy",
      core = "Chaos Strike hangs a Fel Glaive over every enemy it hits, and Blade Dance over every enemy its last " ..
          "strike hits. Cleaves count as Chaos Strike's own: Chaos Cleave's hits, and Sweeping Strikes' or Blade " ..
          "Flurry's just after a Chaos Strike. Up to 4 Fel Glaives hang over each enemy for 8 sec, each new one " ..
          "renewing them all. Every second each enemy's glaives drop their fel bolts on it: 3.2% of your attack " ..
          "power as Shadow damage for each glaive. Each glaive's bolt gives you 1 Rage, up to 4 a volley. Eye " ..
          "Beam overcharges your glaives: for 2 sec, as long as its channel, every enemy's glaives drop their " ..
          "bolts every 0.25 sec instead, and their 8 sec starts again.",
      loop = "Chaos Strike and Blade Dance hang Fel Glaives over your enemies; Eye Beam once your target carries " ..
          "three or four.",
      mods = {
        { name = "Lingering Glaives",
          text = "Your Fel Glaives stay 10 sec instead of 8: they outlast Blade Dance's cooldown." },
        { name = "Glaive Legion",
          text = "Chaos Strike hangs 2 Fel Glaives over its target instead of 1." },
        { name = "Ricochet Glaives",
          text = "Chaos Strike's glaive ricochets: it also hangs a Fel Glaive over the nearest other enemy within " ..
              "8 yards of its target." },
        { name = "Glaive Storm",
          text = "An enemy with 4 Fel Glaives over it takes their bolts every 0.75 sec instead of every second." },
        { name = "Splitting Glaive",
          text = "Blade Dance hangs 2 Fel Glaives over each enemy it hits instead of 1." },
        { name = "Fel Bombardment",
          text = "While 3 or more enemies carry your Fel Glaives, your fel bolts deal 25% more." },
        { name = "Searing Bolts",
          text = "Each fel bolt also burns its enemy for 25% of its damage over 4 sec." },
        { name = "Focused Fire",
          text = "Fel bolts deal 30% more to an enemy with no other enemy within 6 yards of it." },
        { name = "Volatile Glaives",
          text = "When an enemy's Fel Glaives run out or it dies, they burst: 8% of your attack power for each " ..
              "glaive as Shadow damage to every enemy within 8 yards of it." },
        { name = "Searing Gaze",
          text = "Each tick of Eye Beam (every 0.2 sec) deals an extra 8% of your attack power." },
        { name = "Lasting Overcharge",
          text = "Eye Beam's overcharge lasts 2 sec longer: 4 sec in all." },
        { name = "Chaos Gaze",
          text = "Eye Beam's cooldown is 20 sec instead of 30." },
        { name = "Gaze Glaives",
          text = "Eye Beam hangs a Fel Glaive over every enemy it hits." },
        { name = "Overcharged Afterglow",
          text = "For 5 sec after an overcharge ends, your fel bolts deal 30% more." },
        { name = "Burning Gaze",
          text = "Enemies hit by your Eye Beam take 20% more from your fel bolts for 8 sec." },
      },
      builds = {
        { name = "The Storm of Blades", mods = { "Splitting Glaive", "Fel Bombardment", "Lasting Overcharge" },
          text = "Each Blade Dance hangs two glaives over the whole pack, every bolt hits harder, and the " ..
              "overcharge lasts longer." },
        { name = "The Siege Engine", mods = { "Glaive Storm", "Volatile Glaives", "Chaos Gaze" },
          text = "Eye Beam every 20 sec, faster bolts on enemies under four glaives, and every glaive bursting " ..
              "when it ends." },
        { name = "The Executioner's Eye", mods = { "Glaive Legion", "Focused Fire", "Lasting Overcharge" },
          text = "Chaos Strike fills your target two glaives at a time; bolts hit harder when it stands alone, and " ..
              "overcharges last longer." },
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
          "attacks included, also deals a Spellstrike of that school for 14% of your blade power (your spell power " ..
          "for that school, or half your attack power if that is higher). Each melee ability that lands adds a " ..
          "Spellbound stack, up to 15; stacks last 20 sec. Each stack stores 0.5 sec of casting (0.75 sec at 10 or " ..
          "more): your Bound Spell's cast time is cut by what is stored, it spends the stacks it used, and it deals " ..
          "35% of your blade power more for each one (Frostbolt spends 5 to become instant). An instant or " ..
          "channeled Bound Spell spends 2 stacks (it needs 2) for 40% more damage. At 5 stacks you are Attuned: " ..
          "your Spellstrikes gain their school's effect (Fire burns, Frost slows, Arcane criticals add a stack, " ..
          "Nature arcs to a second enemy, Shadow and Holy heal). At 10, Spellsteel: Spellstrikes deal 50% more. At " ..
          "15, Unleashed: your next Bound Spell is instant and free, spends all 15, deals 100% more, and your " ..
          "weapons burst on its target for 250% of your blade power. Your Bound Spell deals 25% more to an enemy " ..
          "you have struck in melee in the last 5 sec.",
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
        { name = "Bound Rush",
          text = "The first melee ability that lands on a new target adds 3 Spellbound stacks. This can happen " ..
              "once every 15 sec." },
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
          text = "Your Spellstrikes also hit every other enemy within 8 yards of the target for 20% of their " ..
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
          "mind-numbing fan of knives venom burst poison bomb lethal dosage assassin's edge hunger for blood " ..
          "cloud concentrated dose cycle",
      slots = { "Venom", "Burst", "Recovery" },
      builtFrom = "Your poisons and Mutilate (Toxin)",
      spentWith = "Envenom (the Toxin Burst)",
      resource = "Toxin on the enemy, up to 12",
      core = "Your poisons and Mutilate build Toxin on an enemy: each Instant Poison hit, Deadly Poison dose, Wound " ..
          "Poison hit and Mutilate adds 1 Toxin, up to 12. Toxin lasts 20 sec, renewed each time more is added. " ..
          "Envenom spends it in a Toxin Burst: 25% of your attack power as Nature damage for each Toxin on its " ..
          "target, and each Toxin deals 10% more for every Toxin burst with it (120% more at 12), 10% more if " ..
          "your Deadly Poison is at 5 doses on it, and 3 Energy back for each Toxin. Every " ..
          "other enemy within 8 yards has its own Toxin burst at 35%. A Venom Cloud then rises where the target " ..
          "stood; 3 sec later it gives every other enemy within 8 yards a dose of your Deadly Poison. Envenom works " ..
          "on any enemy with your poison or Toxin on it. The rune also teaches: Venom Burst in place of Fan of " ..
          "Knives (every enemy within 10 yards takes 15% of your attack power as Nature damage, 2 Toxin and your " ..
          "weapons' poisons); Poison Bomb (35 Energy, 15 sec cooldown: thrown at a spot within 20 yards, a cloud " ..
          "reaching 8 yards for 6 sec that deals 22% of your attack power as Nature damage and 1 Toxin each second " ..
          "to every enemy in it); Lethal Dosage (10 Energy, 45 sec cooldown, melee range: doubles the target's " ..
          "Toxin, up to 12, and sets your Deadly Poison on it to 5 doses); and, if you know Hunger for Blood, " ..
          "Assassin's Edge in its place (15 Energy, 1 min cooldown), your burst window: for 10 sec each of your " ..
          "Rogue abilities that lands applies every poison you can use, fills the enemy's Toxin to 12 (every " ..
          "Envenom a full burst), and discharges 6% of your attack power as Nature damage for each Toxin on it " ..
          "to every enemy within 8 yards of it.",
      loop = "Poison your weapons, Mutilate to build Toxin, Envenom to burst it; Poison Bomb and Venom Burst on " ..
          "packs.",
      spells = {
        ["Fan of Knives"] = "Becomes Venom Burst.",
        ["Hunger for Blood"] = "Becomes Assassin's Edge.",
      },
      mods = {
        { name = "Virulent Coating",
          text = "Each Deadly Poison dose adds 2 Toxin instead of 1." },
        { name = "Mutilating Venom",
          text = "Mutilate adds 2 Toxin instead of 1." },
        { name = "Concentrated Dose",
          text = "Lethal Dosage adds 3 Toxin before it doubles, and its cooldown is 30 sec instead of 45." },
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
          text = "Envenom bursts the Toxin on the other enemies within 8 yards at 60% instead of 35%." },
        { name = "Hungering Venom",
          text = "While Assassin's Edge is on you, the Toxin Burst deals 100% more." },
        { name = "Venom Rush",
          text = "The Toxin Burst gives 5 Energy back for each Toxin instead of 3." },
        { name = "Leeching Venom",
          text = "The Toxin Burst heals you for 10% of the damage it deals." },
        { name = "Relentless Venom",
          text = "The Toxin Burst leaves 1 combo point on its target for every 6 Toxin it burst." },
        { name = "Venom Cycle",
          text = "Each Envenom takes 3 sec off Poison Bomb's cooldown and 10 sec off Lethal Dosage's." },
        { name = "Envenomed Blades",
          text = "After each Envenom, your poisons have a 15% higher chance to apply for 6 sec." },
      },
      builds = {
        { name = "The Toxicologist", mods = { "Seeping Venom", "Lethal Dose", "Envenomed Blades" },
          text = "Every Deadly Poison hit adds Toxin, and you spend it in one stronger burst." },
        { name = "The Plague Doctor", mods = { "Virulent Coating", "Pandemic", "Venom Rush" },
          text = "Spread Toxin through a pack and get lots of Energy back from each burst." },
        { name = "The Cutthroat", mods = { "Concentrated Dose", "Hungering Venom", "Venom Cycle" },
          text = "Lethal Dosage more often and for more Toxin, then burst it for double damage under Assassin's " ..
              "Edge." },
      },
    },
    { id = 68,
      name = "Rune of the Nightmantle",
      role = "Melee DPS (Rogue, Subtlety)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_Nightmantle",
      keywords = "rogue subtlety shadow shade clone mirror ambush backstab hemorrhage stealth vanish surge chorus " ..
          "gathering nightmantle",
      slots = { "Shade", "Clone", "Mantle" },
      builtFrom = "Backstab and Hemorrhage (Shades)",
      spentWith = "Shadow Ambush (Shadow Clones)",
      resource = "Shades, 1-5",
      core = "Ambush becomes Shadow Ambush (40 Energy): your own Ambush, with its damage, talents and combo points, " ..
          "usable in or out of stealth. In combat it also costs 3 Shades; in Stealth or Vanish it costs none. " ..
          "Shades are stacks you hold, up to 5, for 30 sec (renewed when you gain more): Backstab gives 2 and " ..
          "Hemorrhage 1. Each Ambush calls a Shadow Clone behind its target for 8 sec (up to 3 at once; a fourth " ..
          "replaces the oldest). The first clone repeats the Ambush for 140% of its damage, then while they stand, " ..
          "clones repeat your auto attacks, Backstabs, Hemorrhages and Shadow Ambushes on that enemy for 35% of " ..
          "their damage, as Shadow damage. Each clone strike also hits every other enemy within 5 yards of the " ..
          "target for 25% of it. An Ambush from Stealth or Vanish calls two clones.",
      loop = "Backstab and Hemorrhage for Shades, Shadow Ambush at 3 to call a clone, Eviscerate with the combo " ..
          "points.",
      mods = {
        { name = "Deep Shadows",
          text = "You hold up to 8 Shades instead of 5, and they last 60 sec instead of 30." },
        { name = "Quick Shades",
          text = "Backstab gives 3 Shades instead of 2." },
        { name = "Gathering Shades",
          text = "Hemorrhage gives 1 more Shade for each clone standing." },
        { name = "Shade Surge",
          text = "Every 3rd Backstab makes your next Shadow Ambush cost no Shades." },
        { name = "Unseen Blade",
          text = "Backstab no longer needs you behind your target, but costs 75 Energy instead of 60." },
        { name = "Twin Shadows",
          text = "Each Ambush calls two clones instead of one, but each stays 6 sec instead of 8." },
        { name = "Lasting Clones",
          text = "Clones stay 11 sec instead of 8." },
        { name = "Mirror Edge",
          text = "Clones repeat your auto attacks, Backstabs, Hemorrhages and Shadow Ambushes for 55% of their " ..
              "damage instead of 35%." },
        { name = "Umbral Sweep",
          text = "Each clone strike hits the other enemies for 35% instead of 25%." },
        { name = "Shadow Chorus",
          text = "A Shadow Ambush made while 2 or more clones stand calls two clones." },
        { name = "Shadow's Fuel",
          text = "Each clone called gives you 7 Energy." },
        { name = "Night's Edge",
          text = "Ambush deals 40% more, and so does its clone's repeat." },
        { name = "Fading Strike",
          text = "Each clone that fades takes 30 sec off Vanish's cooldown." },
        { name = "Clone's Gift",
          text = "Each clone that fades gives you 1 Shade." },
        { name = "Executioner's Shade",
          text = "Clones repeat your Backstabs for 65% of their damage instead of 35% against an enemy below 35% " ..
              "health." },
      },
      builds = {
        { name = "The Mirror Hall", mods = { "Quick Shades", "Lasting Clones", "Clone's Gift" },
          text = "Gather Shades fast and keep clones up longer, so the next Shadow Ambush comes before they fade." },
        { name = "The Umbral Host", mods = { "Unseen Blade", "Umbral Sweep", "Clone's Gift" },
          text = "Backstab from any side while every clone strike hits every enemy around its target." },
        { name = "The Night Chorus", mods = { "Deep Shadows", "Shadow Chorus", "Night's Edge" },
          text = "Save up to 8 Shades for stronger Ambushes, each calling two clones once two already stand." },
      },
    },
    { id = 69,
      name = "Rune of the Tempest of Steel",
      role = "Melee DPS (Warrior)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_TempestOfSteel",
      keywords = "warrior arms fury whirlwind cleave heroic strike cyclone tempest steel storm whip pull squall " ..
          "shred execute",
      slots = { "Gale", "Edge", "Wind" },
      builtFrom = "Whirlwind (Steel Cyclones)",
      spentWith = "Heroic Strike and Cleave (whips)",
      resource = "Steel Cyclones, up to 2",
      core = "Whirlwind sets a Steel Cyclone spinning at your target (at you if your target is more than 8 yards " ..
          "away) for 8 sec. You can have 2 at once; a third replaces the oldest. Every second a cyclone cuts every " ..
          "enemy within 5 yards of it for 11.25% of your attack power as Physical damage, then drifts to another " ..
          "enemy within 15 yards. Your Physical damage bonuses raise the cuts. Heroic Strike and Cleave whip your " ..
          "cyclones: a whip makes a cyclone's next cut deal 100% more, and each cyclone holds up to 2 whips, using " ..
          "one per cut. Whirlwind pulls the cyclones you already have to you before setting the new one spinning, " ..
          "and each one pulled cuts at once.",
      loop = "Whirlwind on cooldown for cyclones; spend leftover Rage on Cleave or Heroic Strike to whip them.",
      mods = {
        { name = "Long Gale",
          text = "Cyclones spin 10 sec instead of 8." },
        { name = "Wide Gale",
          text = "Cyclones cut enemies within 8 yards instead of 5." },
        { name = "Twin Gale",
          text = "Whirlwind sets two cyclones spinning, but each cuts for 55% of the usual damage." },
        { name = "Converging Gale",
          text = "While your two cyclones are within 8 yards of each other, their cuts deal 30% more." },
        { name = "Storm Lash",
          text = "Heroic Strike and Cleave put 2 whips on each cyclone instead of 1, and each cyclone holds up to 3 " ..
              "whips." },
        { name = "Honed Steel",
          text = "Cuts deal 25% more." },
        { name = "Bleeding Steel",
          text = "Each cut makes its enemy bleed for 40% of the cut's damage over 6 sec." },
        { name = "Gathering Storm",
          text = "Each cut makes that cyclone's next cut 8% stronger, up to 56% stronger." },
        { name = "Shredding Steel",
          text = "Each cut shreds its enemy: your cuts deal 4% more to it for 10 sec, stacking up to 5 times." },
        { name = "Executing Steel",
          text = "Cuts deal 60% more to enemies below 35% health." },
        { name = "Storm Rage",
          text = "Each enemy a cut hits gives you 1 Rage, up to 3 Rage a second." },
        { name = "Steel Wind",
          text = "Each cyclone that fades heals you for 2% of your maximum health." },
        { name = "Ceaseless Whirl",
          text = "Each whip takes 1 sec off Whirlwind's cooldown." },
        { name = "Tailwind",
          text = "Each cyclone that fades makes your next Heroic Strike or Cleave cost no Rage and whip every " ..
              "cyclone twice. Once every 6 sec." },
        { name = "Steel Squall",
          text = "Every 15 sec in combat, your next Whirlwind makes all your cyclones cut twice a second for 4 sec." },
      },
      builds = {
        { name = "The Hurricane", mods = { "Long Gale", "Honed Steel", "Steel Squall" },
          text = "Longer, stronger cyclones that cut twice a second after a Whirlwind every 15 sec." },
        { name = "The Maelstrom", mods = { "Wide Gale", "Shredding Steel", "Ceaseless Whirl" },
          text = "Wide cyclones shred the whole pack, and every whip brings Whirlwind back sooner." },
        { name = "The Bladewind", mods = { "Twin Gale", "Bleeding Steel", "Tailwind" },
          text = "Two cyclones per Whirlwind leave enemies bleeding, and each one fading sets up a free double whip." },
      },
    },
    { id = 76,
      name = "Rune of the Exorcist",
      role = "Ranged DPS (Paladin, Holy)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_Exorcist",
      keywords = "paladin holy exorcism judgement holy wrath hallowed ground sanctity detonation burn ranged aoe " ..
          "exorcist",
      slots = { "Hallowing", "Detonation", "Aftermath" },
      builtFrom = "Exorcism into the Hallowed Ground",
      spentWith = "Judgement or Holy Wrath",
      resource = "Sanctity, up to 5",
      core = "Exorcism has no cooldown, and it hallows the ground around its target: a Hallowed Ground that reaches " ..
          "8 yards from that spot and lasts 12 sec, renewed by each Exorcism on an enemy inside it. You have one at " ..
          "a time: an Exorcism on an enemy outside it moves it there. Each Exorcism into the ground adds a " ..
          "Sanctity, a stack you hold, up to 5 (kept when the ground moves). Judgement on an enemy in the ground, " ..
          "or Holy Wrath from anywhere, " ..
          "detonates it: every enemy in the ground takes 30% of your spell power as Holy damage for each Sanctity, " ..
          "and the Judgement's target takes 50% more. Holy Wrath counts each Sanctity 1.5 times. The detonation " ..
          "spends the Sanctity. While you hold 3 or more Sanctity, the Hallowed Ground burns: 5% of your spell " ..
          "power as Holy damage each second to every enemy in it. Your Judgements reach 30 yards. " ..
          "Opener: after 3 sec out of combat, your first Exorcism of the next pull fills your Sanctity. An " ..
          "opener not used in the first 15 sec of the pull is lost.",
      loop = "Exorcism for Sanctity (the ground burns from 3); detonate at 4 or more with Judgement or Holy Wrath.",
      mods = {
        { name = "Deep Sanctity",
          text = "You can hold up to 8 Sanctity instead of 5." },
        { name = "Searing Exorcism",
          text = "Exorcism also hits every other enemy in the Hallowed Ground for 50% of its damage." },
        { name = "Divine Fervor",
          text = "An Exorcism that lands as a critical hit adds 3 Sanctity instead of 1." },
        { name = "Crowded Hallow",
          text = "An Exorcism adds 2 Sanctity instead of 1 while 3 or more enemies stand in the Hallowed Ground." },
        { name = "Sacred Soil",
          text = "The Hallowed Ground burns at any Sanctity and for 50% more, and adds 1 Sanctity every 3 sec while " ..
              "an enemy stands in it." },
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
        { name = "The Purifier", mods = { "Sacred Soil", "Exorcist's Wrath", "Purging Flames" },
          text = "The burning ground fills itself with Sanctity, and every detonation leaves the pack burning." },
        { name = "The Inquisitor", mods = { "Crowded Hallow", "Judged", "Hallowed Echo" },
          text = "Exorcisms into a crowded ground fill it fast, and Judgement detonates it hard on one enemy, then " ..
              "again 2 sec later." },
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
          "strike scourge strike diseases wraith wraiths ricochet chorus legion ranged single target deathcaller",
      slots = { "Wraiths", "Ricochet", "Deathcall" },
      builtFrom = "Your diseases' ticks",
      spentWith = "Death Coil",
      resource = "Wraiths, up to 5",
      core = "Spell power powers your Death Knight spells: for Death Coil, Icy Touch, Howling Blast and your " ..
          "diseases, each point of spell power counts as 3.5 attack power when that is more than your own attack " ..
          "power. Blood Strike infects its target with Blood Plague. Plague Strike (instead of " ..
          "Blood Plague) and Scourge Strike infect it with Rotting Plague: Shadow damage every 3 sec for 15 sec. " ..
          "Each time one of your diseases deals damage, you gain 5 Runic Power and a Wraith rises at your side: " ..
          "Frost Fever raises a Frost Wraith, Blood Plague and Rotting Plague a Shadow Wraith. You hold up to 5 " ..
          "Wraiths (a new one replaces the oldest), and each fades after 30 sec. Icy Touch also raises a Frost " ..
          "Wraith, and Howling Blast one for each enemy it hits that has your Frost Fever (up to 3). Death Coil " ..
          "infects its target with Blood Plague if it has none, and 30% of the time turns a spent rune into a ready " ..
          "Death rune. Each Death Coil hurls your oldest Wraith: it strikes the coil's target for 50% of the coil's " ..
          "damage as Frost or Shadow damage, then bounces to another enemy within 15 yards for 25% of that and " ..
          "gives it its disease (Frost Fever or Blood Plague). " ..
          "Opener: after 3 sec out of combat, the first Wraith you raise in the next pull raises 5. An opener " ..
          "not used in the first 15 sec of the pull is lost.",
      loop = "Keep your three diseases up; Death Coil whenever a Wraith waits.",
      mods = {
        { name = "Hungering Dead",
          text = "When Death Coil lands as a critical hit, its Wraith strikes the target twice." },
        { name = "Plague Wraiths",
          text = "Shadow Wraiths strike 15% harder, and each strike also hits every other enemy within 8 yards for " ..
              "12% of it." },
        { name = "Restless Dead",
          text = "In combat, every Wraith waiting at your side strikes your target every 4 sec for 22% of a hurled " ..
              "Wraith's strike." },
        { name = "Death's Chorus",
          text = "Every 20 sec, your next Death Coil also makes every other Wraith at your side strike its target " ..
              "for 72% of a hurled Wraith's strike, and you keep them." },
        { name = "Frozen Wraiths",
          text = "Frost Wraiths strike 40% harder." },
        { name = "Long Ricochet",
          text = "A hurled Wraith bounces to every other enemy within 15 yards instead of one, each for 40% of its " ..
              "strike instead of 25%." },
        { name = "Rebound",
          text = "After bouncing, the Wraith strikes the coil's target again for 25% of its strike." },
        { name = "Reaper's Coil",
          text = "Wraiths strike 60% harder at enemies below 35% health." },
        { name = "Festering Coil",
          text = "Wraiths strike 12% harder for each of your diseases on their enemy (36% with all three)." },
        { name = "Rotting Ricochet",
          text = "Wraiths strike 50% harder at enemies with your Rotting Plague, and a Shadow Wraith's bounce gives " ..
              "Rotting Plague instead of Blood Plague when you have it out." },
        { name = "Bitter Frost",
          text = "Each Frost Wraith strike also deals 30% of its damage again as Frost damage over 6 sec." },
        { name = "Soul Harvest",
          text = "Each Wraith strike raises your Frost and Shadow damage by 2% for 10 sec, stacking up to 10%." },
        { name = "Wraith Bomb",
          text = "Every fifth Wraith you hurl also explodes, dealing 51% of a hurled Wraith's strike as Shadow " ..
              "damage to every enemy within 8 yards of its target." },
        { name = "Necrotic Mark",
          text = "Enemies a Wraith strikes take 10% more Frost and Shadow damage from you for 8 sec." },
        { name = "Howling Legion",
          text = "Howling Blast makes every Wraith at your side strike every enemy it hit for 51% of a hurled " ..
              "Wraith's strike, and you keep them. Once every 10 sec." },
      },
      builds = {
        { name = "The Frost Lich", mods = { "Frozen Wraiths", "Rebound", "Bitter Frost" },
          text = "Hard-hitting Frost Wraiths that strike twice and leave Frost damage over time." },
        { name = "The Plaguelord", mods = { "Restless Dead", "Festering Coil", "Soul Harvest" },
          text = "Keep all three diseases up so waiting Wraiths keep striking and every strike raises your damage." },
        { name = "The Bonecaller", mods = { "Plague Wraiths", "Long Ricochet", "Wraith Bomb" },
          text = "Wraiths bounce through the whole pack and explode in it." },
      },
    },
    { id = 78,
      name = "Rune of the Thornstorm",
      role = "Ranged DPS (Druid, nature)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_Thornstorm",
      keywords = "druid balance nature moonfire insect swarm hurricane thorns spread thorn storm pull overgrowth " ..
          "aoe thornstorm",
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
        { name = "Overgrowth",
          text = "A Thorn planted in an enemy that already holds 5 takes root in the nearest enemy within 10 yards " ..
              "instead." },
        { name = "Rebounding Briars",
          text = "Each Hurricane strike that tears 3 or more Thorns out of an enemy leaves 1 Thorn behind in it." },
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
        { name = "The Tempest", mods = { "Overgrowth", "Cyclone of Thorns", "Bursting Bramble" },
          text = "Full enemies spill their Thorns onto the pack, and torn Thorns splash and burst through it." },
      },
    },
    { id = 70,
      name = "Rune of the Wildfire Trapper",
      role = "Melee DPS (Hunter, Survival)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_WildfireTrapper",
      keywords = "hunter survival melee raptor strike mongoose bite trap traps immolation explosive freezing frost " ..
          "snake black arrow explosive shot wildfire bomb bombs satchel fuse tripwire kindling fire",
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
        { name = "Deep Satchel",
          text = "Your satchel holds up to 6 Bombs instead of 4, and loaded Bombs last 45 sec." },
        { name = "Live Fuse",
          text = "Raptor Strike or Mongoose Bite with no Bombs loaded loads 1 Bomb instead. Once every 10 sec." },
        { name = "Tripwire",
          text = "When one of your traps goes off on an enemy, it loads 1 Bomb (not Freezing Trap)." },
        { name = "Shrapnel Bomb",
          text = "Every enemy a Bomb hits also bleeds for 30% of that damage over 6 sec." },
        { name = "Heavy Charge",
          text = "Bombs deal 25% more to the enemy you throw them at." },
        { name = "Wide Blast",
          text = "Each Bomb also hits every other enemy within 8 yards of its target for 20% of its damage." },
        { name = "Napalm",
          text = "Each volley sets the ground under its target on fire for 6 sec: every second, every enemy " ..
              "within 6 yards takes 3.5% of your attack power as Fire damage." },
        { name = "Kindling",
          text = "Bombs deal 20% more to an enemy burning from your Immolation Trap, and each volley lays your " ..
              "Immolation Trap's burn on its target and every other enemy within 8 yards for 6 sec." },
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
        { name = "The Demolitionist", mods = { "Deep Satchel", "Heavy Charge", "Cluster Volley" },
          text = "A deeper satchel makes for bigger volleys, and big volleys hit your target much harder." },
        { name = "The Trapline", mods = { "Packed Powder", "Napalm", "Trapper's Ambush" },
          text = "Traps load more Bombs and burst Bombs of their own, while each volley sets the ground on fire." },
        { name = "The Wildfire", mods = { "Tripwire", "Wide Blast", "Chain Reaction" },
          text = "Traps going off refill the satchel, Bombs splash nearby enemies, and each burst brings your traps " ..
              "back much sooner." },
      },
    },
    { id = 90,
      name = "Rune of the Raptor Pack",
      role = "Melee DPS (Hunter, Survival: AoE)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_RaptorPack",
      keywords = "hunter survival melee raptor raptors pack rake bleed rend ferocity mongoose bite strike pounce " ..
          "marked prey dodge parry bloodlust matriarch guardian aoe",
      slots = { "Rake", "Pack", "Instinct" },
      builtFrom = "Raptor Strike (a Ferocity for each enemy it rakes)",
      spentWith = "Mongoose Bite",
      resource = "Ferocity, up to 10",
      core = "Raptor Strike rakes: every other enemy within 5 yards in front of you takes 50% of its damage. Every " ..
          "enemy it hits bleeds with Raptor Rend (15% of your attack power over 6 sec) and gives you a Ferocity, " ..
          "up to 10, for 20 sec. Mongoose Bite spends 2 Ferocity for each Raptor it calls, up to 5 at once. A " ..
          "Raptor is your guardian, not your pet, and stays 10 sec; you can have 5, and a new one sends the oldest " ..
          "away. Every 1.5 sec each Raptor leaps to a bleeding enemy within 15 yards, one it did not just hit if it " ..
          "can, and rakes it and every enemy within 4 yards of it for 16% of your attack power, renewing their " ..
          "Raptor Rend. With the Rune of the Wildfire " ..
          "Trapper also bound, Raptor Strike both rakes and throws your Bombs; Mongoose Bite throws them only " ..
          "when you hold fewer than 2 Ferocity, and calls Raptors instead when you hold more.",
      loop = "Raptor Strike into the pack to make it bleed and build Ferocity; Mongoose Bite at 2 or more to call " ..
          "Raptors, and keep raking so they always have bleeding prey.",
      mods = {
        { name = "Wide Rake",
          text = "Raptor Strike rakes every enemy within 5 yards around you, not just in front." },
        { name = "Deep Rend",
          text = "Raptor Rend deals 25% of your attack power over 8 sec." },
        { name = "Blood Frenzy",
          text = "Ferocity stacks to 14, and each Ferocity you hold makes Raptor Strike deal 2% more." },
        { name = "Torn Flesh",
          text = "Raptor Strike gives 2 Ferocity instead of 1 for each enemy it hits that is already bleeding from " ..
              "Raptor Rend." },
        { name = "Blood Scent",
          text = "Each attack you dodge or parry gives you 1 Ferocity, at most once every 2 sec." },
        { name = "Matriarch",
          text = "The first Raptor of each call is a Matriarch, twice the size, and her rakes deal double." },
        { name = "Long Hunt",
          text = "Raptors stay 15 sec instead of 10." },
        { name = "Pack Tactics",
          text = "Raptors leap every 1 sec instead of every 1.5 sec." },
        { name = "Pack Pounce",
          text = "Mongoose Bite sends every Raptor already out leaping at once at its target." },
        { name = "Marked Prey",
          text = "Raptors leap first to the enemy you last hit with Raptor Strike and rake it 30% harder." },
        { name = "Feeding Frenzy",
          text = "Each Raptor rake heals you for 0.5% of your maximum health." },
        { name = "Primal Bond",
          text = "Each Raptor that leaves gives you a Ferocity." },
        { name = "Alpha Leap",
          text = "Mongoose Bite with 10 Ferocity leaps you to its target and stuns it for 1 sec." },
        { name = "Circling Pack",
          text = "While 3 or more Raptors are out, you take 10% less damage." },
        { name = "Bloodlust",
          text = "Each enemy that dies while bleeding from your Raptor Rend gives you 2 Ferocity." },
      },
      builds = {
        { name = "The Stampede", mods = { "Wide Rake", "Pack Tactics", "Primal Bond" },
          text = "Rake all around you, Raptors leap every second, and each one that leaves feeds the next call." },
        { name = "The Matriarch", mods = { "Deep Rend", "Matriarch", "Feeding Frenzy" },
          text = "Longer, deeper bleeds, a huge Matriarch leading every call, and each rake heals you." },
        { name = "The Ambush", mods = { "Torn Flesh", "Marked Prey", "Bloodlust" },
          text = "Raking bleeding enemies builds Ferocity fast, Raptors pile onto your Raptor Strike's target, and " ..
              "every bleeding kill feeds the next call." },
      },
    },
    { id = 71,
      name = "Rune of the Fel Tempest",
      role = "Melee DPS (Demon Hunter, Havoc)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_FelTempest",
      keywords = "demon hunter havoc blade dance eye beam fel storm tempest tornado whirl fire aoe pack",
      slots = { "Storm", "Fury", "Wake" },
      builtFrom = "Blade Dance and Eye Beam",
      spentWith = "The storms, on their own",
      resource = "Fel Storms, up to 3",
      core = "Blade Dance spins up a Fel Storm where you stand, lasting 6 sec. Eye Beam opens a Greater Fel Storm " ..
          "at its target, lasting 12 sec, that deals 50% more and reaches farther. Up to 3 storms can be up at a " ..
          "time; a new one makes the oldest fade. Every second, each storm strikes every enemy within 5 yards of it " ..
          "(7 for a Greater storm) for 2.44% of your attack power as Fire damage, then moves to another enemy within " ..
          "10 yards, picking enemies it has not hit yet first. A storm deals 20% more for each different enemy it " ..
          "has hit or each time it has struck, whichever is more, up to 5 (100% more): even a lone enemy builds it.",
      loop = "Blade Dance and Eye Beam on cooldown to raise storms; Chaos Strike in between.",
      mods = {
        { name = "Hurricane",
          text = "Up to 5 storms can be up at a time instead of 3, and Blade Dance's storms last 10 sec instead of " ..
              "6." },
        { name = "Gaze of the Tempest",
          text = "Eye Beam's Greater Fel Storm lasts 20 sec instead of 12." },
        { name = "Twin Dance",
          text = "Blade Dance also spins up a second Fel Storm at your target, lasting 4 sec." },
        { name = "Storm Chaser",
          text = "Storms move to enemies up to 20 yards away instead of 10, and a storm with no enemy to move to " ..
              "follows you." },
        { name = "Eye of Chaos",
          text = "Eye Beam makes every storm already up strike at once, and each one gains 1 build-up." },
        { name = "Raging Winds",
          text = "Storms deal 30% more." },
        { name = "Wide Gale",
          text = "Storms strike every enemy within 8 yards instead of 5 (a Greater storm 10 instead of 7)." },
        { name = "Dancing Winds",
          text = "Blade Dance within 8 yards of a storm makes the nearest storm strike at once and last 2 sec " ..
              "longer (up to twice its normal time)." },
        { name = "Searing Winds",
          text = "Every enemy a storm hits burns for 40% of that strike over 6 sec." },
        { name = "Fel Surge",
          text = "A Greater Fel Storm strikes and moves twice a second for its first 4 sec." },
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
          text = "A storm at full strength (5 different enemies hit, or 5 strikes) deals 50% more." },
      },
      builds = {
        { name = "The Maelstrom", mods = { "Gaze of the Tempest", "Wide Gale", "Fel Scar" },
          text = "One long Greater storm and wide reach, and every storm bursts on the pack when it fades." },
        { name = "The Dancer", mods = { "Hurricane", "Raging Winds", "Dancing Tempest" },
          text = "Up to five longer storms, and their strikes bring Blade Dance back sooner for more." },
        { name = "The Brand", mods = { "Eye of Chaos", "Dancing Winds", "Fel Brand" },
          text = "Eye Beam and Blade Dance make the storms strike more often, and everything they hit takes 8% " ..
              "more from you." },
      },
    },
    { id = 72,
      name = "Rune of the Plaguefield",
      role = "Melee DPS (Death Knight)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_Plaguefield",
      keywords = "death knight blood unholy death and decay blood boil heart strike diseases frost fever blood " ..
          "plague rot ripe plaguefield eruption shadow aoe pack",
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
        { name = "Chain Eruption",
          text = "An eruption on a ripe enemy also erupts the Rot of every other enemy within 5 yards of it at 50% " ..
              "strength, without spending it." },
        { name = "Heartrot",
          text = "Heart Strike's eruption deals 60% more." },
        { name = "Seething Eruption",
          text = "Every enemy an eruption hits takes 40% of that damage again over 6 sec." },
        { name = "Bursting Rot",
          text = "Each eruption also deals 1.5 sec worth of the Rot's damage at once to every enemy it hits." },
        { name = "Lingering Rot",
          text = "An eruption leaves 3 Rot behind instead of starting over at 0." },
        { name = "Rotting Blades",
          text = "Heart Strike's eruption hits every enemy in the field instead of only the ones it strikes, and " ..
              "deals 30% more." },
        { name = "Plague Burst",
          text = "When an enemy's Rot turns ripe, it erupts at 50% strength without spending the Rot." },
        { name = "Grave Hunger",
          text = "The Rot deals 30% more to enemies below 35% health." },
        { name = "Shifting Grave",
          text = "Moving your Plaguefield with Death and Decay first erupts the Rot of every enemy in the old field." },
      },
      builds = {
        { name = "The Rotting Earth", mods = { "Virulent Ground", "Bursting Rot", "Plague Burst" },
          text = "Rot grows faster, every eruption adds a burst of Rot damage, and ripe Rot erupts on its own." },
        { name = "The Boiling Grave", mods = { "Mass Grave", "Boiling Ground", "Lingering Rot" },
          text = "The bigger the pack, the harder the Rot hits, and every eruption leaves a head start for the next." },
        { name = "The Heart of Rot", mods = { "Desecration", "Heartrot", "Plague Burst" },
          text = "Focus one enemy: Heart Strike erupts the Rot under it, and ripe Rot bursts between strikes." },
      },
    },
}

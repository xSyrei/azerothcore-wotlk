-- The Legendary Runes the server builds (src/runes.cpp numbers them; each from its own design doc). The first draft's
-- twenty placeholder runes are gone. Modifiers: 3 per slot, in slot order; keywords: words the panel's search also
-- finds a rune by. retired: taken out while its design is reworked (src/runes.cpp, RETIRED_RUNES): not listed.
EmberforgeRunesCatalog = {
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
          text = "Lightning Bolt deals 20% more, and its arc hits every other enemy within 10 yards for 40% of its " ..
              "damage each, instead of one for 20%." },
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
        { name = "Stormheart",
          text = "Each time an enemy's hit uses up one of your Lightning Shield orbs, you gain Thunder equal to 1% " ..
              "of your maximum health, once every 3 sec." },
        { name = "Consecrated Storm",
          text = "While you stand in your own Consecration, attacks you dodge, parry or block add 30% more Thunder." },
        { name = "Reverberating Impact",
          text = "Thunder Clap's Thunder Strike deals 50% of the Thunder released instead of 25%." },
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
    { id = 87,
      name = "Rune of the Rising Tide",
      role = "Healer (Healing Stream Totem, Healing Wave)",
      roles = { "HEALER" },
      icon = "Ability_Rune_RisingTide",
      keywords = "shaman restoration water nature totem healing stream healing wave earth shield chain heal " ..
          "tidewell tide surge group",
      slots = { "Tide", "Surge", "Totem" },
      builtFrom = "Your heals on allies near your Tidewell Totem",
      spentWith = "The Tidal Surge as the totem fades",
      resource = "The Tide, up to 3600% of your spell power",
      core = "Healing Stream Totem becomes the Tidewell Totem (20 sec cooldown). It stands for 15 sec and heals " ..
          "as your Healing Stream Totem does. 150% of every heal you cast on an ally within 30 yards of it is " ..
          "stored as Tide, overhealing too: Healing Wave stores 300%, and each Earth Shield charge that heals " ..
          "there stores 600%. Each Chain Heal jump near it counts as its own heal. The Tide holds up to 3600% of " ..
          "your spell power, and the number on your Tidewell buff shows how full it is, in percent. When the " ..
          "totem fades, or you plant a new one, the Tidal Surge splits the Tide among the 6 most injured allies " ..
          "within 30 yards of it, the most injured getting the most. Totemic Recall takes it back and releases the " ..
          "surge at once, at full strength. While Mana Tide Totem also stands, every ally the surge heals regains " ..
          "2% of their mana.",
      loop = "Plant the Tidewell where the group stands, heal through it, then let the surge land as damage peaks.",
      mods = {
        { name = "Deep Well",
          text = "The Tide holds up to 5400% of your spell power." },
        { name = "Overflow",
          text = "Overhealing near the totem is stored at 300%, whatever the heal." },
        { name = "Earthen Tide",
          text = "Each Earth Shield charge that heals stores 1200% instead of 600%, and the ally carrying your " ..
              "Earth Shield counts as near the totem wherever they are." },
        { name = "Swift Tide",
          text = "A Healing Wave cast with Nature's Swiftness stores three times as much." },
        { name = "Living Tide",
          text = "Your Earthliving heals store 300% instead of 150%." },
        { name = "Cresting Surge",
          text = "The Tidal Surge reaches up to 8 allies." },
        { name = "Breaking Wave",
          text = "The surge's overhealing on each ally becomes a shield for 8 sec." },
        { name = "Undertow",
          text = "30% of what the surge heals is also dealt as Nature damage, split among the enemies within 10 " ..
              "yards of the totem." },
        { name = "Riptide Surge",
          text = "The 2 most injured allies the surge heals also get your Riptide." },
        { name = "Tidal Recall",
          text = "A surge released by Totemic Recall heals 20% more and takes 10 sec off the Tidewell Totem's " ..
              "cooldown." },
        { name = "Rooted Spring",
          text = "The Tidewell Totem stands for 20 sec." },
        { name = "Wandering Spring",
          text = "The Tidewell Totem follows you, 4 yards behind." },
        { name = "Tidal Force Spring",
          text = "While Tidal Force is on you, every heal stores twice as much." },
        { name = "Cleansing Spring",
          text = "Each surge removes one poison and one disease from every ally it heals." },
        { name = "Spring of Plenty",
          text = "Each surge restores 1% of your maximum mana for every ally it heals." },
      },
      builds = {
        { name = "The Reservoir", mods = { "Deep Well", "Cresting Surge", "Rooted Spring" },
          text = "Fill longer, hold more, flood the whole raid every 20 sec." },
        { name = "The Earthwarden", mods = { "Earthen Tide", "Breaking Wave", "Wandering Spring" },
          text = "Tank healing fills the well wherever you go; the surge shields the group." },
        { name = "The Tidecaller", mods = { "Swift Tide", "Tidal Recall", "Tidal Force Spring" },
          text = "Burst-fill on demand and recall the surge exactly when the damage lands." },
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
    { id = 86,
      name = "Rune of the Crane's Teachings",
      role = "Healer (Monk, Mistweaver: melee healing)",
      roles = { "HEALER" },
      icon = "Ability_Rune_CranesTeachings",
      keywords = "monk mistweaver melee fistweaving tiger palm blackout kick rising sun kick gust mist renewing " ..
          "enveloping thunder focus tea chi-ji crane heal",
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
          "4 sec longer (up to twice its full length). Thunder Focus Tea makes your next Blackout Kick count as 4 " ..
          "Teachings without spending yours, and its gusts heal 50% more. A Spinning Crane Kick spin that hits 3 " ..
          "or more enemies gives a Teaching (once per Spinning Crane Kick). A gust on an ally whose Renewing Mist " ..
          "has 3 sec or less left renews it for 6 sec. While Chi-Ji is out, every gust also heals a second injured " ..
          "ally.",
      loop = "Tiger Palm to learn, Blackout Kick to send the lessons out as healing gusts, and Rising Sun Kick to " ..
          "swell every Renewing Mist and Enveloping Mist you have laid.",
      mods = {
        { name = "Diligent Student",
          text = "Each Tiger Palm gives 2 Teachings instead of 1, and your Teachings stack up to 6 instead of 4." },
        { name = "Palm of the Crane",
          text = "Tiger Palm also heals your most injured ally within 30 yards for 75% of your spell power." },
        { name = "Whirling Lessons",
          text = "Every Spinning Crane Kick spin that hits 3 or more enemies gives a Teaching, not just the first " ..
              "one. Needs Spinning Crane Kick." },
        { name = "Focused Study",
          text = "Thunder Focus Tea also gives you 4 Teachings and takes 5 sec off Rising Sun Kick's cooldown. " ..
              "Needs Thunder Focus Tea." },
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
        { name = "Font Gust",
          text = "Allies your Essence Font touched in the last 8 sec take 50% more healing from your gusts. Needs " ..
              "Essence Font." },
        { name = "Crane Wings",
          text = "While Chi-Ji is out, Blackout Kick counts 2 more Teachings. Needs Invoke Chi-Ji." },
        { name = "Deep Rising",
          text = "Rising Mist makes your mists last 6 sec longer instead of 4." },
        { name = "Mist Burst",
          text = "Rising Mist heals 5% more for each ally it reaches, up to 50% more." },
        { name = "Jade Rising",
          text = "Rising Sun Kick renews your Refreshing Jade Wind to its full length while it is up. Needs " ..
              "Refreshing Jade Wind." },
        { name = "Woven Cocoon",
          text = "Each Rising Sun Kick takes 8 sec off Life Cocoon's cooldown. Needs Life Cocoon." },
        { name = "Echo of Revival",
          text = "Each Rising Sun Kick takes 6 sec off Revival's cooldown, and Revival is a Rising Mist too. Needs " ..
              "Revival." },
      },
      builds = {
        { name = "The Flurry", mods = { "Diligent Student", "Twin Gusts", "Mist Burst" },
          text = "Long kick chains, two gusts a kick: the raid healer." },
        { name = "The Weaver", mods = { "Palm of the Crane", "Renewing Gust", "Deep Rising" },
          text = "Kicks plant Renewing Mists and Rising Sun Kick keeps them all up." },
        { name = "The Red Crane", mods = { "Focused Study", "Crane Wings", "Woven Cocoon" },
          text = "Cooldown windows: Thunder Focus Tea and Chi-Ji turn every kick into a storm of gusts." },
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
              "striking every enemy along it for 70% each. A lone marked enemy takes the full strike." },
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
          text = "Each acolyte casts its Sermon at a different enemy with your Shadow Word: Pain, your target " ..
              "first. Acolytes left over cast at your target." },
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
          "20% faster, and each Frostbolt or Ice Lance strikes its target again as Moonfrost for 30% of its hit. " ..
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
          text = "Your first Flamestrike each Dawn is instant." },
        { name = "Wildfire Dawn",
          text = "Dawn sears harder and wider: 18% of the hit, to every enemy within 10 yards of the target." },
        { name = "Warm Dawn",
          text = "Dawn mends you for 1% of your maximum health every second." },
        { name = "Midsummer",
          text = "Your Fire spells deal 35% more at Dawn instead of 25%." },
        { name = "Deep Dusk",
          text = "Moonfrost strikes for 45% of the hit instead of 30%." },
        { name = "Howling Dusk",
          text = "Blizzard deals 60% more at Dusk." },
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
          text = "Frostfire Bolt is always in season: shatter with it for 50% more, an instant Flamestrike each " ..
              "Dawn, and a hard Dusk." },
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
          "for 290% of Eviscerate's damage and sweeps every other enemy within 8 yards of it for 30% of its " ..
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
          text = "The phantom's sweep hits the other enemies for 40% of its strike (116% of Eviscerate's damage " ..
              "each) instead of 30%." },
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
      keywords = "hunter pet beast spectral wolf companion summon kill command multi-shot bleed physical hunter's " ..
          "mark arcane shot icy touch frost fever lightning bolt mend pet",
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
          "hunts for 4 sec joins every second. A beast's bite deals 15% more to an enemy with your Hunter's Mark. " ..
          "Arcane Shot on a beast's prey makes the next bite on it within 6 sec deal 20% more.",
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
          text = "Multi-Shot hits every enemy, sending a beast at each." },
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
              "your ranged attack power, and every other enemy within 5 yards of it for half that." },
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
      keywords = "mage arcane blast missiles barrage explosion evocation mana pressure unbound echo burst",
      slots = { "Pressure", "Steering", "Unbound" },
      builtFrom = "Arcane Blast",
      spentWith = "Arcane Missiles",
      resource = "Pressure, up to 60% (your mana spent)",
      core = "Pressure raises your Arcane damage by up to 60% as your mana falls: none at full mana, all of it at " ..
          "20% mana or less (the buff shows the bonus as its stacks). Arcane Blast burns 4% of your maximum " ..
          "mana, 1.5% more for each of its own stacks, and can't be cast without it; Arcane Explosion burns 2% " ..
          "and deals 150% more. Arcane Missiles costs no mana and is your spell for the bottom: at 20% mana or " ..
          "less it deals 30% more and each missile gives 3% of your maximum mana back, never lifting you above " ..
          "20% (so Pressure stays whole); above 20% it gives nothing back. " ..
          "Arcane Barrage spends 15% (whatever is left, at most) and clears Arcane Blast's stacks. " ..
          "Arcane Blast, Arcane Missiles and Arcane Barrage deal 15% more. " ..
          "Evocation becomes Mind Unbound (1 min cooldown): it restores all your mana, and for 10 sec your " ..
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
          text = "Falling to 20% mana or less fires a free Arcane Barrage at your target that spends no mana. Once " ..
              "every 20 sec." },
        { name = "Deep Focus",
          text = "Below 50% mana, Arcane Blast casts 20% faster." },
        { name = "Splitting Missiles",
          text = "Each Arcane Missile also hits another enemy within 8 yards of its target for 40% of its damage." },
        { name = "Echoing Barrage",
          text = "Arcane Barrage also hits every other enemy within 8 yards of its target for 50% of its " ..
              "damage." },
        { name = "Siphoning Explosion",
          text = "Arcane Explosion deals 25% more and gives 1% of your maximum mana back for each enemy it hits (5% " ..
              "at most)." },
        { name = "Deep Barrage",
          text = "Arcane Barrage spends 25% of your maximum mana instead of 15% and deals 40% more." },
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
          text = "Each Arcane Barrage takes 5 sec off Mind Unbound's cooldown." },
      },
      builds = {
        { name = "The Brink", mods = { "Overdraw", "Deep Barrage", "Long Unbound" },
          text = "Live at the bottom of your mana: Arcane Blasts paid in health, deep Barrages, a long Mind Unbound." },
        { name = "The Storm", mods = { "Steep Descent", "Deep Barrage", "Collapse" },
          text = "Full Pressure from 40% mana for Arcane Explosion, and Mind Unbound ends in a collapse on the pack." },
        { name = "The Rush", mods = { "Brink", "Echoing Barrage", "Mind Rush" },
          text = "Barrages that echo and bring Mind Unbound back sooner, with Brink's extra Pressure near empty." },
      },
    },
    { id = 35,
      name = "Rune of the Splintered Crown",
      role = "Ranged DPS (Mage, Frost)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_SplinteredCrown",
      keywords = "mage frost frostbolt icicle ice shard splinter shatter crown ice lance cone of cold blizzard " ..
          "hailstorm frostbite howling blast icy touch frost shock slow frozen field avalanche cold front",
      slots = { "Formation", "Winter", "Arctic Force" },
      builtFrom = "Frostbolt",
      spentWith = "Ice Lance",
      resource = "Splinters, up to 15",
      core = "A Frostbolt that hits forms 2 Icicles above you: 1 sec later they strike the same enemy for 20% of " ..
          "that Frostbolt's damage each. It also adds 2 Splinters to your crown, 4 on a critical strike, shown as " ..
          "Icicles in the ring above your head. With the crown already full (15), a Frostbolt looses 2 more " ..
          "Icicles instead. Ice Lance looses the crown: one Icicle for each Splinter, 27% of your power each, and " ..
          "each one shatters onto every other enemy within 8 yards of its target for 5%. Your power is your " ..
          "Frostbolt: the average of its recent hits, so every talent and critical strike that grows Frostbolt " ..
          "grows the crown (never less than an untalented Frostbolt). Loosing a full crown makes your next " ..
          "Frostbolt instant, and it " ..
          "adds 4 Splinters. Each second of Blizzard's channel adds 2 Splinters, and out of combat the crown " ..
          "refills itself in 3 sec, so every fight opens with it full.",
      loop = "Frostbolt fills the crown and powers it; Ice Lance looses it all into one enemy.",
      mods = {
        { name = "Howling Icicles",
          text = "Howling Blast looses an Icicle at each enemy it hits (up to 5), 6% of your power each, and each " ..
              "adds a Splinter." },
        { name = "Icy Grasp",
          text = "Icy Touch works as a Frostbolt: it forms 2 Icicles above you that strike its target 1 sec later " ..
              "for 20% of your power each, and adds 2 Splinters (4 on a critical strike)." },
        { name = "Frost Shards",
          text = "Frost Shock looses 2 Icicles at its target, 20% of your power each, and each adds a Splinter." },
        { name = "Hailstorm",
          text = "Blizzard adds 3 Splinters a second instead of 2, and each second it looses an Icicle at the enemy " ..
              "it damaged with the most health, 6% of your power." },
        { name = "Cone of Icicles",
          text = "Cone of Cold looses an Icicle at each enemy it hits (up to 5), 6% of your power each, and each " ..
              "adds a Splinter." },
        { name = "Glacial Spear",
          text = "Frostbolt's Icicles deal 50% more: 30% of the Frostbolt's damage each." },
        { name = "Splintering Ice",
          text = "Your other Icicles shatter too, not only the crown's: each also hits every other enemy within 8 " ..
              "yards for 35% of its damage. With no other enemy that close, it deals 30% more instead." },
        { name = "Permafrost",
          text = "Your Icicles and shatters slow their enemy by 20% for 3 sec and deal 25% more to a slowed enemy." },
        { name = "Deepening Frostbite",
          text = "Your Icicles leave Frostbite for 6 sec, stacking up to 5 times: your Frostbolt and Ice Lance deal " ..
              "10% more to that enemy for each stack (50% more at 5)." },
        { name = "Shatter",
          text = "Your Icicles and shatters deal double damage to a rooted or frozen enemy (Frost Nova, Freeze), " ..
              "and 50% more to one below 35% health." },
        { name = "Avalanche",
          text = "The crown's Icicles deal 50% more: about 40% of your power each." },
        { name = "Shatterpoint",
          text = "The crown's shatters deal 60% more: 8% of your power onto every enemy near the target." },
        { name = "Frozen Field",
          text = "Loosing a full crown freezes the ground under the target for 6 sec: enemies within 8 yards take " ..
              "6% of your power every second and are slowed by 50%." },
        { name = "Refreeze",
          text = "After you loose a full crown, the next one starts with 5 Splinters." },
        { name = "Cold Front",
          text = "Loosing a full crown makes your next 3 Frostbolts instant instead of 1, and each adds 4 Splinters." },
      },
      builds = {
        { name = "The Avalanche", mods = { "Cone of Icicles", "Splintering Ice", "Shatterpoint" },
          text = "Cone of Cold to fill the crown, then shatter it across the whole pack." },
        { name = "The Spear", mods = { "Frost Shards", "Deepening Frostbite", "Cold Front" },
          text = "One enemy: Frostbolt, Ice Lance, three instant Frostbolts, again." },
        { name = "The Blizzard", mods = { "Hailstorm", "Shatter", "Frozen Field" },
          text = "Blizzard to fill the crown, Frost Nova, then Ice Lance onto the frozen pack." },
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
      keywords = "mage fire flamestrike blast wave dragon's breath living bomb word of flame eruption inferno " ..
          "sermon ground sigil aoe pack",
      slots = { "Word", "Eruption", "Sermon" },
      builtFrom = "Flamestrike (a Word of Flame each)",
      spentWith = "Blast Wave (every Word erupts)",
      resource = "Words of Flame, up to 3",
      core = "Flamestrike lays a Word of Flame where it lands: a burning sigil 8 yards across that lasts 12 sec, " ..
          "up to 3 at once (a 4th takes the oldest's place). Every second it deals 4.5% of your Fire spell power " ..
          "as Fire damage to every enemy in it. Blast Wave speaks them: every Word within 30 yards erupts for 60% " ..
          "of your spell power to every enemy in it and grows 2 yards (3 times at most); the Words stay. A Living " ..
          "Bomb exploding inside a Word plants a fresh Living Bomb on another enemy within 10 yards without one " ..
          "(6 of yours at most). Dragon's Breath becomes the Inferno Sermon (1.5 min), taught even without " ..
          "Dragon's Breath: a cone of fire 12 yards ahead for 100% of your spell power to every enemy in it, and " ..
          "a Word under them at once. For 10 sec your Flamestrike is instant and your Words burn twice as fast.",
      loop = "Keep 3 Words under the pack with Flamestrike and Living Bomb in them, Blast Wave to make them " ..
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
        { name = "Bomb Litany",
          text = "An eruption plants your Living Bomb on the healthiest enemy in the Word without one." },
        { name = "Pillar of Flame",
          text = "An eruption leaves a pillar of flame for 3 sec: 10% of your spell power every second to every " ..
              "enemy within 4 yards." },
        { name = "Long Sermon",
          text = "The Inferno Sermon lasts 15 sec instead of 10." },
        { name = "Dragon Tongue",
          text = "The Sermon's cone sets its enemies burning for 60% of its hit more over 6 sec." },
        { name = "Fire and Brimstone",
          text = "During the Sermon, each Living Bomb that explodes lays a small Word under it (5 yards, 6 sec)." },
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
        { name = "The Bombardier", mods = { "Kindled Ground", "Bomb Litany", "Fire and Brimstone" },
          text = "Living Bombs on every enemy, and more Words wherever they burst." },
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
          "as fully charged and spends nothing; the rune teaches you Arcane Power if you don't have it. With " ..
          "Arcane Mind bound too: Arcane Barrage gives 2% of your maximum mana back for each charge it spends, " ..
          "Mind Unbound counts as Arcane Power, and each Arcane Blast in it gives 2 charges.",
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
          "Starfire's damage, strikes every other enemy within 6 yards for 30% of that, and marks its target " ..
          "with Moonlit Prey for 8 sec. Up to 3 owls can wait to dive at once; one whose target dies fades. Your " ..
          "Wrath on an enemy with Moonlit Prey calls the owl back through it: this return strike deals 30% of your " ..
          "Nature spell power and uses up the Prey. An owl diving on your Moonfire target makes that Moonfire last " ..
          "2 sec longer, up to 6 sec more for each cast. Owls dive 20% harder on your Hunter's Mark target, and " ..
          "there the return strike also hits one other enemy within 8 yards for half. " ..
          "Opener: after 3 sec out of combat, your first Starfire of the next pull calls 3 owls at once. An " ..
          "opener not used in the first 15 sec of the pull is lost.",
      loop = "Starfire to send owls diving; Wrath the enemies they mark to call them back.",
      mods = {
        { name = "Moonpiercer",
          text = "Owls deal 20% more to the enemy they dive on: 90% of the Starfire's damage. Their hits on nearby " ..
              "enemies are unchanged." },
        { name = "Silver Wings",
          text = "Each dive strikes the other enemies within 6 yards for 35% of its damage instead of 30%." },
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
          text = "The return strike also deals 15% of your Nature spell power to every other enemy within 6 " ..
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
          "a collision: 100% of your Arcane spell power to that enemy and 90% of that to every other enemy " ..
          "within 8 yards. It then leaves Moonlight on the target for 18 sec. Your Wrath on an enemy with Moonlight " ..
          "flares: 40% of your Nature spell power to it and 75% of that to every other enemy within 8 yards, " ..
          "then leaves fresh Sunlight, so the cycle starts again. Up to 5 enemies can carry your Sunlight or " ..
          "Moonlight at once (the oldest loses it). A collision on your Moonfire target also hits the nearest other " ..
          "enemy within 8 yards for 40% of it. Each flare on your Insect Swarm target makes it last 2 sec longer, " ..
          "up to 6 sec more for each cast. Lightning Bolt on an enemy with Moonlight also flares, for 75% of a " ..
          "normal flare, but leaves no Sunlight; once every 6 sec per enemy. " ..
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
        { name = "Flame Eclipse",
          text = "A collision on your Flame Shock target also deals 45% of your Fire spell power as Fire damage to " ..
              "every enemy the collision strikes." },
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
          text = "Each flare leaves a field for 4 sec: each second, every enemy within 6 yards of it takes 12% " ..
              "of your Arcane spell power. Up to 4 fields can be out at once." },
        { name = "Insect Renewal",
          text = "Flares on your Insect Swarm target deal 40% more and spread that Insect Swarm, with the time it " ..
              "has left, to every enemy within 8 yards that lacks it." },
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
          "maximum health to it. Maul during the guard releases the impact, once per guard: every enemy in a " ..
          "10-yard cone in front of you takes 75% of your attack power plus all the damage the guard has absorbed " ..
          "so far (that part at most 40% of your maximum health). The guard stays up afterwards until it is used up " ..
          "or runs out; leaving Bear Form ends it. Mangle marks its target for 6 sec: it deals you 5% less damage, " ..
          "and an impact that hits it also deals 20% of your attack power, with extra threat, to every enemy within " ..
          "8 yards of it. Earth Shock during the guard makes your next impact deal 15% more, half as Nature damage.",
      loop = "Barkskin in Bear Form, Mangle and Swipe while the guard soaks, then Maul for the impact.",
      mods = {
        { name = "Crushing Champion",
          text = "The impact deals 30% more damage." },
        { name = "Packbreaker",
          text = "The impact deals 10% more for each enemy it strikes past the first (50% more at most)." },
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
          text = "Hold a whole pack: a bigger guard, and an impact that hits harder the more it hits and grabs " ..
              "their attention." },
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
          "your Fire spell power on every enemy within 8 yards of its target. Broadside is a finishing move (35 " ..
          "Energy, 12 sec cooldown): three blasts, each dealing 45% of your attack power plus 7% per combo point as " ..
          "Fire damage to its target and every other enemy within 8 yards.",
      loop = "Sabre Slash until Opening Shot is ready, Eviscerate, then Pistol Shot; Broadside spends points on " ..
          "packs.",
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
          text = "Fire Blast's powder explosion deals 60% more." },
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
              "on every enemy within 6 yards of it. Once every 8 sec." },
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
          "power as Nature damage to every enemy within 8 yards of it. Discharge: while your Lightning Shield " ..
          "is up, your melee abilities also strike their target with it, once a second: its usual damage plus a " ..
          "third of your Nature spell power plus 10% of your attack power. The shield keeps its charges.",
      loop = "Stormstrike, then Lava Lash the same enemy; your swings and Flame Shock keep resetting both.",
      mods = {
        { name = "Thunderbomb",
          text = "Stormstrike becomes Thunderbomb: you throw a bomb at an enemy up to 20 yards away that bursts 1 " ..
              "sec later for 65% of your weapon damage as Nature damage to every enemy within 8 yards. Each " ..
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
          text = "Lava Lash becomes Magma Breaker: 35% of your weapon damage as Fire damage to every enemy in a " ..
              "10-yard cone in front of you, and your Flame Shock on any of them spreads to all of them." },
        { name = "Molten Spread",
          text = "Lava Lash spreads your Flame Shock from its target to every enemy within 8 yards that lacks " ..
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
              "attack power as Nature damage to every enemy within 8 yards." },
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
          text = "Each discharge also strikes every other enemy within 8 yards of its target for half its " ..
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
          "power as Fire damage to every enemy within 8 yards, each left with a fresh Cinder Wound.",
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
            "Fire damage to every enemy within 8 yards, each left with a whole Cinder Wound.",
        ["Rake"] = "Your bleed lets Fire Blast ignite Cinder Wound on this enemy.",
        ["Rip"] = "Your bleed lets Fire Blast ignite Cinder Wound on this enemy.",
      },
      mods = {
        { name = "Cinderclaw",
          text = "Cinder Wound deals 30% more damage." },
        { name = "Wildfire Claws",
          text = "Blazing Strike hits every other enemy within 5 yards for half its damage, instead of one for " ..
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
          text = "Fire Blast on your Flame Shock target copies its Cinder Wound to every enemy within 8 yards of it " ..
              "instead of one." },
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
            "your attack power as Frost damage to every enemy within 8 yards, each slowed 50% for 4 sec.",
        ["Shred"] = "Shatters your Frozen Prey on this enemy for 200% of your attack power as Frost damage.",
        ["Mangle (Cat)"] = "Shatters your Frozen Prey on this enemy for 200% of your attack power as Frost damage.",
      },
      mods = {
        { name = "Predator's Fang",
          text = "The shatter deals 15% more damage." },
        { name = "Killing Frost",
          text = "The shatter deals 45% more to an enemy below 35% health." },
        { name = "Glacial Claws",
          text = "The shatter also hits every other enemy within 8 yards of its target for 40% of its damage." },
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
              "Glacial Burst, 100% of your attack power as Frost damage to every enemy within 8 yards, each " ..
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
      core = "Blood Boil becomes Crimson Communion: 20 Rage instead of a Blood rune, a 6 sec cooldown. It links " ..
          "every enemy it hits to you for 10 sec. Blood Reclamation: in combat, 22.5% of all the damage " ..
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
        ["Blood Boil"] = "Crimson Communion: links every enemy it hits to you for 10 sec. Costs 20 Rage and " ..
            "has a 6 sec cooldown instead of its Blood rune.",
        ["Blood Strike"] = "On a linked enemy: Crimson Strike, 55% of your attack power as Shadow damage, and a " ..
            "pulse of 30% of your attack power as Shadow damage to the other links, once every 2 sec.",
      },
      mods = {
        { name = "Sovereign Bond",
          text = "Your selected enemy deals you 5% less damage while it is linked and within 20 yards of you." },
        { name = "Bloodbound Court",
          text = "The rune's own damage to linked enemies is 25% higher." },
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
          "worldheart shield druid guardian tank blood strike judgment consecration earth shield thunder clap death " ..
          "coil",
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
        { name = "Bloodstone Command",
          text = "Blood Strike within 6 sec of Earth Shock's command gives you an absorb of 6% of your maximum " ..
              "health for 4 sec, once for each command." },
        { name = "Judgment of the Elements",
          text = "Judgment repeats your last command (if given within 10 sec) at half strength, once every 8 sec." },
        { name = "Deepstone Heart",
          text = "Worldguard reduces damage taken by 11% instead of 8%. It still needs a shield equipped." },
        { name = "Wide Communion",
          text = "Your commands reach 12 yards from the totem, and the Frost " ..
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
          "cooldown): 15% less damage taken for 6 sec, and meanwhile Covenant Lash also hits every other enemy " ..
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
          text = "During Dark Intercession, Covenant Lash hits the other enemies within 6 yards for 75% of its " ..
              "damage instead of 50%." },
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
          "Drain Soul on a Rift's host, that Rift lashes every 1.5 sec. " ..
          "Opener: after 3 sec out of combat, your first Shadow Bolt or Death Coil of the next pull opens a " ..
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
          text = "Every third lash of a Rift erupts for 27% of your spell power on every enemy within 8 yards " ..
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
      slots = { "Gale", "Wind", "Sentence" },
      builtFrom = "Howling Blast (Northwind, Gale Force), Frost Strike and Icy Touch (Gale Force)",
      spentWith = "Obliterate on a marked enemy (every stack)",
      resource = "Gale Force, up to 5; Northwind on what Howling Blast hits, 18 sec",
      core = "Howling Blast marks each enemy it hits with Northwind for 18 sec, gives back the Unholy rune it " ..
          "spent, and gives you a stack of Gale Force (20 sec, up to 5) for each enemy it hits, up to 3. Every " ..
          "second, the Northwind gale deals 7% of your attack power as Frost damage to each marked enemy, 8% more " ..
          "for each stack of Gale Force. Frost Strike on a marked enemy gives 2 stacks and deals 20% of your " ..
          "attack power as Frost damage; Icy Touch on a marked enemy gives 2. Obliterate on a marked enemy passes " ..
          "the sentence: it spends all your Gale Force on the Howling Storm, 40% of your attack power as Frost " ..
          "damage for each stack (200% at 5) to every marked enemy. Chains of Ice on a marked enemy freezes the " ..
          "ground under it for 4 sec (one patch at a time): each second, every enemy within 6 yards of it takes 10% " ..
          "of your attack power or spell power, whichever is higher, as Frost damage. The gale and the storm grow " ..
          "with your Frost damage bonuses.",
      loop = "Howling Blast to mark the pack, Frost Strike to build Gale Force, Obliterate to spend it all on the " ..
          "storm.",
      mods = {
        { name = "Glacial Edge",
          text = "The gale deals 25% more damage." },
        { name = "Rimeblade",
          text = "Obliterate on a marked enemy also deals 40% of your attack power as Frost damage to it, and half " ..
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
          text = "The frozen ground from Chains of Ice deals 50% more damage and slows its enemies by 25%." },
        { name = "Winter's Return",
          text = "Frost Strike's extra Frost damage on a marked enemy is 40% of your attack power instead of 20%." },
        { name = "Horn of the North",
          text = "Horn of Winter deals 30% of your attack power as Frost damage to every marked enemy and gives you " ..
              "2 stacks of Gale Force." },
        { name = "Decaying Ice",
          text = "The gale deals 40% more damage to enemies standing in your Death and Decay." },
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
        { name = "The Endless Winter", mods = { "Horn of the North", "Sharpened Wind", "Relentless North" },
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
      keywords = "hunter marksmanship aimed shot trueshot aim arrows volley rapid fire hunters mark arcane shot " ..
          "chimera shot silencing shot serpent sting steady shot execute single target",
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
          "can critically strike; armor reduces it). On your Hunter's Mark target Trueshot leaves Exposed Target " ..
          "for 6 sec: your next Arcane Shot or Chimera Shot on it deals 20% more. Silencing Shot makes your next " ..
          "Trueshot within 8 sec also deal 30% of your ranged attack power as Arcane damage.",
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
        { name = "Arcane Infusion",
          text = "Silencing Shot also gives you 3 Aim." },
        { name = "Perfect Shot",
          text = "Trueshot's arrows deal 25% more." },
        { name = "Marked Weakness",
          text = "Exposed Target lasts for your next 2 Arcane Shots or Chimera Shots on that enemy, and each deals " ..
              "60% more instead of 20%." },
        { name = "Arcane Arrow",
          text = "Silencing Shot's extra Arcane damage is 110% of your ranged attack power instead of 30%." },
        { name = "Venom Arrow",
          text = "Each Trueshot arrow on your Serpent Sting target also deals 10% of your ranged attack power as " ..
              "Nature damage." },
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
        { name = "The Arcane Marksman", mods = { "Arcane Infusion", "Arcane Arrow", "Follow-Up Shot" },
          text = "Silencing Shot before Trueshot for Aim and a big Arcane blast, then a hard Arcane Shot." },
      },
    },
    { id = 89,
      name = "Rune of the Coiled Serpent",
      role = "Ranged DPS (Hunter, single target)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_CoiledSerpent",
      keywords = "hunter serpent sting chimera shot venom poison nature steady shot arcane shot aimed shot kill " ..
          "shot multi-shot readiness hunters mark viper sting scorpid sting silencing shot rapid fire black " ..
          "arrow single target",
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
          "spends all but 2 Venom (it renews the sting, as always). Kill Shot on an enemy with 6 or more Venom " ..
          "deals 4% more for each and spends none. Aimed Shot on a stung enemy adds 2 Venom, Multi-Shot 1 to each " ..
          "stung enemy it hits, and Readiness fills the Venom on your target to 10. On your Hunter's Mark target " ..
          "the sting's ticks give Venom 50% faster.",
      loop = "Steady Shot to lay the sting, Arcane Shot and Steady Shot to build Venom, Aimed Shot on cooldown, " ..
          "and Chimera Shot to bite once the Venom is high. Kill Shot with 6 or more Venom.",
      mods = {
        { name = "Deep Coil",
          text = "An enemy holds up to 12 Venom instead of 10." },
        { name = "Lingering Venom",
          text = "Chimera Shot leaves 7 Venom instead of 2." },
        { name = "Twin Fangs",
          text = "Your Serpent Sting's ticks can critically strike, and each one that does adds 3 Venom instead " ..
              "of 1." },
        { name = "Scorpid Venom",
          text = "Your Serpent Sting and Scorpid Sting can both be on an enemy. While both are, the sting's ticks " ..
              "build Venom three times as fast. Needs Scorpid Sting." },
        { name = "Viper Coil",
          text = "Viper Sting on an enemy with your Serpent Sting adds 8 Venom, and the Serpent Sting stays. " ..
              "Needs Viper Sting." },
        { name = "Gaping Fang",
          text = "The bite deals 15% of your ranged attack power for each Venom instead of 15%." },
        { name = "Spitting Cobra",
          text = "The bite also hits up to 2 other enemies within 8 yards of the target for 24% of its damage." },
        { name = "Paralytic Fang",
          text = "A bite with 8 or more Venom makes the enemy deal 10% less damage for 6 sec." },
        { name = "Aimed Fang",
          text = "Chimera Shot with 7 or more Venom on the target makes Aimed Shot ready to use again, and Aimed " ..
              "Shot adds 5 Venom instead of 2. Needs Aimed Shot." },
        { name = "Silent Fang",
          text = "Silencing Shot bites too, at 60% strength, and leaves half the Venom. Needs Silencing Shot." },
        { name = "Serpent's Mercy",
          text = "Kill Shot can be used on an enemy with 10 Venom at any health, once every 15 sec." },
        { name = "Shed Skin",
          text = "When an enemy with 6 or more Venom dies, its Venom and your Serpent Sting jump to the nearest " ..
              "enemy within 15 yards." },
        { name = "Coiled Strike",
          text = "Kill Shot on an enemy with 10 Venom deals 25% more and is ready to use again at once, once " ..
              "for each enemy." },
        { name = "Rapid Venom",
          text = "While Rapid Fire is on (or for 6 sec after each Trueshot, with that rune bound), Arcane Shot " ..
              "and Steady Shot add 2 Venom instead of 1. Needs Rapid Fire or Trueshot." },
        { name = "Black Venom",
          text = "Your Black Arrow's ticks add Venom too, and Black Arrow deals 30% more to an enemy with 10 " ..
              "Venom. Needs Black Arrow." },
      },
      builds = {
        { name = "The Viper", mods = { "Deep Coil", "Gaping Fang", "Coiled Strike" },
          text = "A deep well of Venom, a huge bite, and a Kill Shot that strikes twice." },
        { name = "The Cobra", mods = { "Lingering Venom", "Spitting Cobra", "Shed Skin" },
          text = "Venom that stays after each bite, spits on nearby enemies, and moves on when its target dies." },
        { name = "The Black Mamba", mods = { "Twin Fangs", "Aimed Fang", "Black Venom" },
          text = "Critical sting ticks for fast Venom, Aimed Shot after every full bite, and a deadly Black Arrow." },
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
          text = "While Sweeping Strikes is on you, each Beat you gain also strikes another enemy within 8 yards of " ..
              "your target for 40% of your weapon damage." },
        { name = "Thundering Crescendo",
          text = "The Crescendo Wave deals 50% more to the other enemies it hits." },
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
      keywords = "death knight unholy death coil blood boil ghoul husk feast consume frenzy army of the dead " ..
          "lich gargoyle disease plague frost fever blood plague rotting plague scourge strike blood strike " ..
          "bone shield death pact",
      slots = { "Horde", "Feast", "Legion" },
      builtFrom = "Your diseases' ticks and Scourge Strike on them (a Ghoul)",
      spentWith = "Death Coil and Blood Boil (consume up to 5)",
      resource = "Festering Ghouls, no limit",
      core = "Your Frost Fever and Blood Plague raise Festering Ghouls: every 2nd time they deal damage, a Ghoul " ..
          "rises beside that enemy, and Scourge Strike on an enemy with either disease raises one too. There is no " ..
          "limit on how many you can have. A Ghoul stays 15 sec and attacks its enemy every 2 sec for 12% of your " ..
          "attack power as Shadow damage; when that enemy dies it turns on your target or the nearest enemy in the " ..
          "fight. Death Coil consumes up to 5 Ghouls (the nearest its target): for each, it deals 25% more damage " ..
          "and 60% of your attack power more as Shadow damage, so eating a Ghoul is worth more than its last bites; " ..
          "Blood Boil consumes up to 5 (the nearest you) the same way. Ghoul Frenzy no longer needs your Raise " ..
          "Dead ghoul: it sends your Ghouls into a frenzy, attacking 150% faster for 5 sec. Army of the Dead " ..
          "becomes instant: it raises 10 Ghouls on your target, with 5 Liches (a bolt every 2.5 sec for 30% of " ..
          "your attack power) and 5 Gargoyles (a strike every 2 sec for 20%) at your side for 30 sec. While the " ..
          "Army stands, Death Coil is a volley of 3 coils, at your target and up to 2 enemies near it, each giving " ..
          "a different disease: Frost Fever, Blood Plague and Rotting Plague.",
      loop = "Keep your diseases up so Ghouls pile up, then Death Coil or Blood Boil to feast on 5 at a time.",
      mods = {
        { name = "Swollen Ghouls",
          text = "Your Ghouls' attacks deal 40% more damage." },
        { name = "Shambling Horde",
          text = "Scourge Strike on an enemy with your Frost Fever or Blood Plague raises 2 Ghouls instead of 1, " ..
              "and Blood Strike on one raises 2 as well." },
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
        { name = "Bone Feast",
          text = "While Bone Shield is up, each Ghoul consumed restores one of its charges (up to 3 every 20 sec)." },
        { name = "Endless Frenzy",
          text = "Ghoul Frenzy lasts 10 sec instead of 5 and raises 3 Ghouls beside your target." },
        { name = "Frenzied Feast",
          text = "While your Ghouls are frenzied, each one consumed adds 40% damage instead of 25%, and Death " ..
              "Coil's extra damage is 90% of your attack power a Ghoul instead of 60%." },
        { name = "Grand Army",
          text = "Your Army stands 40 sec instead of 30, and its Liches and Gargoyles deal 30% more." },
        { name = "Ebon Plague",
          text = "Enemies hit by a Death Coil or Blood Boil that consumed Ghouls take 15% more Shadow damage from " ..
              "you for 8 sec." },
        { name = "Restless Legion",
          text = "Army of the Dead's cooldown is reduced to 4 min (2 min with Night of the Dead)." },
      },
      builds = {
        { name = "The Glutton", mods = { "Plagueborn", "Gluttonous Feast", "Ebon Plague" },
          text = "Ghouls on every disease tick, and Death Coils that eat 8 of them." },
        { name = "The Necromancer", mods = { "Enduring Ghouls", "Bursting Feast", "Grand Army" },
          text = "A long-lived horde, bursting as you feast, and a bigger Army." },
        { name = "The Frenzied", mods = { "Swollen Ghouls", "Runic Feast", "Frenzied Feast" },
          text = "Frenzy the horde, then feast for 40% a Ghoul with runes coming back." },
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
          text = "The axe deals 10% more, and also strikes every other enemy within 8 yards of the Condemned " ..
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
          text = "Avenger's Shield also hits every other enemy near its target, and its Burden damage is 60% higher." },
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
          "Fire damage to it, and 30% of that to every other enemy within 8 yards. The Cinders are spent, and " ..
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
    { id = 88,
      name = "Rune of the Infernal Bastion",
      role = "Tank (Demon Hunter, Vengeance)",
      roles = { "TANK" },
      icon = "Ability_Rune_InfernalBastion",
      keywords = "demon hunter vengeance tank immolation aura fiery brand embers brand shear torment demon spikes " ..
          "sigil of chains felblade throw glaive chaos nova soul barrier fel metamorphosis fire parry dodge",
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
          "as usual. Shear on a branded enemy adds an Ember even without Immolation Aura. While Demon Spikes is " ..
          "up, each parry adds 2 Embers. Torment adds 2 Embers, at most once every 8 sec. Enemies Sigil of Chains " ..
          "pulls are branded for 4 sec at your current Embers, without spending them.",
      loop = "Keep Immolation Aura up while the pack hits you to stack Embers, then Fiery Brand to brand the pack " ..
          "and turn its blows aside.",
      mods = {
        { name = "Stoked Aura",
          text = "Immolation Aura lasts 3 sec longer." },
        { name = "Banked Coals",
          text = "You hold up to 13 Embers instead of 10." },
        { name = "Searing Skin",
          text = "Each Ember you gain burns the enemy that gave it for 6% of your attack power as Fire damage." },
        { name = "Spiked Embers",
          text = "Raising Demon Spikes adds 3 Embers." },
        { name = "Felblade Kindling",
          text = "Felblade adds 2 Embers." },
        { name = "Wide Brand",
          text = "Fiery Brand brands one more enemy for every Ember instead of every 2." },
        { name = "Searing Brand",
          text = "Your brands burn 50% harder." },
        { name = "Brand of Ruin",
          text = "Branded enemies take 10% more damage from you." },
        { name = "Glaive Brand",
          text = "Throw Glaive brands every enemy it hits for 3 sec at your current Embers, without spending them." },
        { name = "Nova Brand",
          text = "Chaos Nova brands every enemy it stuns for 6 sec at your current Embers, without spending them." },
        { name = "Molten Bulwark",
          text = "Fiery Brand also shields you for 6% of your maximum health for each Ember it spends, for 8 sec." },
        { name = "Cauterize",
          text = "Fiery Brand also heals you for 4.5% of your maximum health for each Ember it spends." },
        { name = "Smoldering Retreat",
          text = "Fiery Brand keeps 5 of the Embers it spends." },
        { name = "Brandshield",
          text = "Soul Barrier absorbs 20% more for each branded enemy within 10 yards of you." },
        { name = "Infernal Form",
          text = "During Fel Metamorphosis, Embers stack up to 20 and each makes you take 2.5% less damage." },
      },
      builds = {
        { name = "The Pyre", mods = { "Banked Coals", "Wide Brand", "Molten Bulwark" },
          text = "Big packs: brand them all and wear the shield." },
        { name = "The Brandkeeper", mods = { "Searing Skin", "Searing Brand", "Smoldering Retreat" },
          text = "More damage: burning skin, hot brands, always some Embers left." },
        { name = "The Furnace Demon", mods = { "Spiked Embers", "Brand of Ruin", "Infernal Form" },
          text = "Demon Form windows with twenty Embers and a crushing brand." },
      },
    },
    { id = 65,
      name = "Rune of the Thousand Whispers",
      role = "Ranged DPS (Priest, Shadow)",
      roles = { "DAMAGER" },
      icon = "Ability_Rune_ThousandWhispers",
      keywords = "priest shadow shadow word: pain mind sear mind blast mind flay shadow word: death vampiric touch " ..
          "devouring plague whispers psychic tide shatter break madness contagion aoe thousand whispers",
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
        { name = "Vampiric Whispers",
          text = "Each tick of your Vampiric Touch adds a Whisper to its target and to every enemy within 10 yards " ..
              "of it." },
        { name = "Plague Whispers",
          text = "Each tick of your Devouring Plague adds 2 Whispers to its target and deals 25% more damage." },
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
        { name = "The Echoing Mind", mods = { "Vampiric Whispers", "Crashing Tide", "Echoing Madness" },
          text = "Vampiric Touch whispers to the whole pack, the Tide hits harder, and every Break strikes twice." },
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
          text = "Each ally Seraphic Flare heals receives 40% more of your healing for 10 sec, and each Flare " ..
              "takes 10 sec off Guardian Seraph's 5 min wait." },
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
          "18% per Magma as Fire damage to its target and every other enemy within 8 yards, which also catches " ..
          "your Flame Shock. The eruption leaves a Lava Pool there for 8 sec: every second it deals 5% of your Fire " ..
          "spell power as Fire damage to every enemy within 8 yards of it and puts your Flame Shock on those " ..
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
          text = "While your Lava Pool lasts, Chain Lightning jumps to every enemy in its reach." },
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
          "to every other enemy within 8 yards, and the imps are gone. Chaos Bolt calls 2 imps; during " ..
          "Metamorphosis, Shadow Bolt and Incinerate call 2. " ..
          "Opener: after 3 sec out of combat, the first Wild Imps you call in the next pull bring 4 more. An " ..
          "opener not used in the first 15 sec of the pull is lost.",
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
          "Drain Soul's target: 31% of your Shadow spell power per Fragment as Shadow damage, and 15% of that to " ..
          "every other enemy within 8 yards of it. Haunt harvests 2 Fragments when it hits. " ..
          "Opener: after 3 sec out of combat, your Soul Fragments fill to 10.",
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
              "to every enemy within 10 yards of the target." },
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
          "bolt on its enemy: 4.3% of your attack power as Shadow damage, and half that to every other enemy " ..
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
          text = "Fel Barrage also hangs a Fel Glaive over every enemy within 30 yards." },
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
          "attacks included, also deals a Spellstrike of that school for 14% of your blade power (your spell power " ..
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
          "their damage, as Shadow damage. Each clone strike also hits every other enemy within 5 yards of the " ..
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
          text = "Each clone strike hits the other enemies for 35% instead of 25%." },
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
          text = "Backstab from any side while every clone strike hits every enemy around its target." },
        { name = "The Night Dancer", mods = { "Deep Shadows", "Dance of Shadows", "Night's Edge" },
          text = "Save up to 8 Shades, then use Shadow Dance for stronger Ambushes that call two clones each." },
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
          "enemy within 5 yards of it for 45% of your attack power as Physical damage, then drifts to another enemy " ..
          "within 15 yards. Your Physical damage bonuses raise the cuts. Heroic Strike and Cleave whip your " ..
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
      keywords = "hunter survival melee raptor raptors pack rake bleed rend ferocity mongoose bite strike wing clip " ..
          "counterattack disengage deterrence monkey explosive frost trap kill command matriarch guardian aoe",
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
          "Raptor Rend. Raptors leap to enemies slowed by your Wing Clip first and rake them 20% harder. " ..
          "Counterattack calls a Raptor without Ferocity. Enemies burned by your Explosive Trap count as bleeding. " ..
          "Disengage leaves a Raptor where you leapt from, once every 20 sec. With the Rune of the Wildfire " ..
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
        { name = "Clipped Wings",
          text = "Wing Clip rakes too: every enemy within 5 yards of you is slowed by it, bleeds and gives you a " ..
              "Ferocity." },
        { name = "Monkey Rake",
          text = "Each attack you dodge while Aspect of the Monkey is on gives you 2 Ferocity." },
        { name = "Matriarch",
          text = "The first Raptor of each call is a Matriarch, twice the size, and her rakes deal double." },
        { name = "Long Hunt",
          text = "Raptors stay 15 sec instead of 10." },
        { name = "Pack Tactics",
          text = "Raptors leap every 1 sec instead of every 1.5 sec." },
        { name = "Raptor Command",
          text = "Kill Command sends every Raptor leaping at once at your pet's target." },
        { name = "Trapped Prey",
          text = "Raptors rake enemies in your Frost Trap for 30% more." },
        { name = "Feeding Frenzy",
          text = "Each Raptor rake heals you for 0.5% of your maximum health." },
        { name = "Primal Bond",
          text = "Each Raptor that leaves gives you a Ferocity." },
        { name = "Alpha Leap",
          text = "Mongoose Bite with 10 Ferocity leaps you to its target and stuns it for 1 sec." },
        { name = "Pack Guard",
          text = "Each attack you parry or deflect during Deterrence calls a Raptor, at most one a second." },
        { name = "Scent of Blood",
          text = "Each enemy your Explosive Trap's blast burns gives you a Ferocity." },
      },
      builds = {
        { name = "The Stampede", mods = { "Wide Rake", "Pack Tactics", "Primal Bond" },
          text = "Rake all around you, Raptors leap every second, and each one that leaves feeds the next call." },
        { name = "The Matriarch", mods = { "Deep Rend", "Matriarch", "Feeding Frenzy" },
          text = "Longer, deeper bleeds, a huge Matriarch leading every call, and each rake heals you." },
        { name = "The Ambush", mods = { "Clipped Wings", "Trapped Prey", "Scent of Blood" },
          text = "Wing Clip and Explosive Trap build Ferocity across the pack, and Raptors tear into your Frost " ..
              "Trap." },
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
          "(7 for a Greater storm) for 9.75% of your attack power as Fire damage, then moves to another enemy within " ..
          "10 yards, picking enemies it has not hit yet first. A storm deals 20% more for each different enemy it " ..
          "has hit or each time it has struck, whichever is more, up to 5 (100% more): even a lone enemy builds it.",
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
          text = "A storm at full strength (5 different enemies hit, or 5 strikes) deals 50% more." },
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

# Changelog

Player-facing changes to Emberforge, newest first. Each entry is also posted as a patch note on the website.

## 2027-01-01: Roles give no bonuses

- **Your role no longer changes how you fight.** Melee and Ranged no longer cause 50% less threat, and Tank no longer
  causes 200% more threat, takes 5% less damage or has 5% more armor. Your role still decides what your rolls and
  the gear made for you favor, and its buff still shows which role you play. Threat now comes from your abilities,
  talents and runes alone: tanks, lean on your taunts and threat abilities; damage dealers, watch your threat.
  Needs the new client patch for the role tooltips.

## 2027-01-01: Rogue abilities and poisons in other builds

Players found Rogue abilities topping the meters in builds with no Rogue rune at all (Hemorrhage at 30% of a Death
Knight build's damage), and poisons hitting very hard. A Rogue ability already deals four times its damage for a
Hero, and another class's rune made it twice as strong again, more than a Rogue rune does. These changes bring each
one back in line on its own; nothing is cut across the board.

- **Rogue abilities and poisons are only made stronger by Rogue runes.** Another class's rune no longer raises
  them; with a Rogue rune they work as before.
- **Hemorrhage no longer gets the extra 50% the other Rogue builders have** (Sinister Strike, Backstab, Ghostly
  Strike, Mutilate). It could be used on spare Energy in any build.
- **Poisons deal twice their damage, not four times** (still 30% more on top): Instant, Deadly, Wound and
  Anesthetic Poison, and the Scarlet Craving's Bloody poisons. A single Instant Poison could outhit a rune's main
  attack.
- **Poisons and weapon enchants roll once per use of an ability that hits several enemies** (Cleave, Whirlwind,
  Fan of Knives, Divine Storm...), on its main target, not once for every enemy it hits. Venom Burst still applies
  your poisons to every enemy, as it says.
- **Rune of the Scarlet Craving, raised to make up for its poisons:** each bleed makes your bleeds deal 20% more
  (was 15%), Serrated Edge bleeds for 25% of the hit (was 20%) and Sanguine Pact makes it 30% a bleed (was 25%).
- **Rune of the Venomweaver, raised to make up for its poisons:** the other enemies' Toxin bursts are 50% of
  their Toxin (was 35%) and Poison Bomb deals 35% of your attack power each second (was 22%).
- **Rune of the Festering Host:** the Festering Ghouls' swings deal 9% of your attack power (was 10.8%); on packs
  they were a third of all the damage.
- The new texts for Poison Bomb, the Scarlet Craving and Open Wounds need the new client patch.

## 2026-12-30: Bug fixes

- **Immolation Aura works in Bear and Cat Form.** So do the other Demon Hunter abilities that cost nothing (Fel
  Rush, Vengeful Retreat, Throw Glaive, Felblade, Darkness, Fiery Brand, Torment, Blur): they were kept out of every
  form. Needs the new client patch.
- **Growl is the Druid's taunt.** The Hunter pet's Growl could be rolled; whoever has it gets it taken away and a
  new ability roll in its place at their next login.
- **The Hunter's Survival Instincts is a talent again**: it comes from a talent roll, not an ability roll (it
  shared its name with the Druid's, which stays an ability, rolled once you know Bear, Dire Bear or Cat Form).
  Anyone who already has it keeps it.
- **Wrecking Crew's tooltip** now says its Enrage raises Physical damage (it always did; the text said all damage).
  Needs the new client patch.

## 2026-12-30: Tank runes hit with your health, heal less

- **Iron Reckoning is redesigned.** Each attack you block, dodge or parry gives you 1 Iron, at any time, and each
  Shield Slam gives you 3 (up to 10, shown on your buffs and on the rune's tracker). Shield Slam releases the Iron
  impact on its target and up to 5 enemies within 8 yards, its own 3 Iron counted first: 6% of your maximum health for
  each Iron to the target and half that to the others (60% and 30% with 10 Iron), exactly as written, and it heals you
  1% of your maximum health for each enemy hit (2% to 6%). The impact can happen at most once every 6 sec; a Shield
  Slam before then just adds its 3 Iron. Shield Block raises the Iron Bulwark for 12 sec, absorbing up to 10% of your
  maximum health, and each Shield Slam takes 3 sec off its cooldown. Its options are reworked to match (Last Bastion,
  Commanding Force, Wide Reckoning, Shielded Advance, Wall of Iron, Fortified Bulwark, Immovable, Retaliation, Echoing
  Slam); your picks are kept. Needs the new client patch for the Iron buff.
- **Hotfix: tank runes hit far too hard** (two tank runes together dealt over 1.2 million a second on a pack). A
  rune's health-based hit was raised many times over after its stated share of your health, and on a pack the shields
  feeding the hits filled up at once. Each such hit is now capped as it lands: Ursoc's Champion's impact 15% and 6% (its
  Mark's Maul 2%), Echoing Thunder's Thunder Strike 40% (Thunder Clap's 15% an enemy), Spirit Bomb's fragments 10% each
  (Volatile Souls 20%), the Infernal Bastion's brand 1% an Ember each second, the Sworn Aegis's strike at most your
  maximum health, and the Sanctified Paragon in the Tank role 5% a second on each enemy.
- **Tank runes deal damage from your maximum health, not your attack power.** Echoing Thunder, Iron Reckoning,
  Ursoc's Champion, the Infernal Bastion and the Soul Reliquary now strike for a share of your maximum health, so
  Stamina gear raises your damage instead of attack power you never stack. Red Communion, the Black Covenant and the
  Primal Worldwarden still use attack power.
- **Tank runes deal more damage**, aimed at a third of a damage rune (most dealt 500 to 2,400 a second on one enemy
  before).
- **Defense rating raises the Sworn Aegis and the Sanctified Paragon (as a tank).** Their damage is 1% higher for
  every 10 Defense rating you have, up to 30% higher. In the Tank role the Paragon's aura adds 4% of your maximum
  health to each tick, in place of your spell power or attack power.
- **Tank runes heal and shield you less.** Their own heals and shields now cover about a tenth of the damage a tank
  takes (about a sixth before), so healers matter again. The cut is largest on Echoing Thunder, Red Communion and the
  Soul Reliquary.
- **Iron Reckoning's heals and shields now match their text.** They were quietly cut to a fifth of what the card
  said (at 9,000 health its impact healed about 400 in all, where the text read 10% of your health an enemy); the
  redesigned card shows what lands.

## 2026-12-29: Veilblade and Spectral Blade brought down, rune pairs evened out

- **The Veilblade and the Spectral Blade together hit far too hard** (over 500K a second on two Creeping Sludges).
  Both runes copy part of a hit you land (Secret Technique's cleave, Sweeping Shadows, Crimson Opening, Phantom
  Strike), and that hit already carried both runes' boosts, so a "half of the hit" strike landed for several times
  the hit. Now both runes' own effects deal 68% less, and neither raises the rest of your damage or the abilities it
  names any more (they were tripled). Together they land near 75K a second
  in that fight, with their lines close on the meter.
- **No rune raises the rest of your damage by more than double** (some tripled it). With two runes bound, the
  stronger boost applied to everything else you do, so a pair could triple both kits. Runes that tripled it make
  their own effects a little stronger instead: alone they deal about what they did (within a few percent; the
  Condemned 16% less on a pack, the Crimson Tempo 12% less on one enemy, the Wild Hunt 9% and the Raptor Pack 8% less
  on one enemy, a little more on a pack), and the rune bound beside them no longer has its whole kit tripled. Changed:
  Astral Convergence, the Condemned, the Crimson Tempo, the Deathcaller, the Duelist, Ember's Wrath, the Festering
  Host, the Final Verdict, the Howling North, the Hungering Rift, Plaguefield, the Radiant Blade, the Raptor Pack,
  Trueshot, Whitefang, the Wild Hunt and the Wildfire Trapper.
- **Heroic dungeon enemies hit 15% softer**: their swings, spells and area spells alike (bosses' enrage and Fury
  unchanged). They were taking groups apart now that tanks no longer shrug everything off.
- **Releasing in a dungeon with several wings** (Scarlet Monastery, Dire Maul, Maraudon) brings you back at the
  entrance of the wing you're in, not the first wing's.
- **Heroic bosses no longer bring the extra floor circles** (Molten Ground, Shadow Eruption, Shockwave, Searing
  Brand). They fight with their own abilities; the fury after 3 minutes stays.
- **Heroic bosses hit 25% softer on top of that** (their swings, spells and summons): they were still one-shotting
  groups. Together with the cut above, a heroic boss now deals about 36% less than before.
- **Classic gear with a single stat now has two.** Every Classic weapon and armor piece (green, blue or purple)
  that had only one stat gets a second that suits it: Stamina beside Strength, Agility, Intellect or anything
  else; Intellect beside Spirit; and beside Stamina the piece's own main stat (Intellect on cloth, Agility on
  leather and mail, Strength on plate). Its old stat stays, and the piece is raised to a full item's worth of
  stats for its level. If a tooltip still shows the old stats, delete the Cache folder in your game folder.
- **Heroic trash fights back.** Every elite in a heroic dungeon now has a Heroic ability that suits what it is:
  casters throw Shadow Bolts, Frostbolts, Fireballs or Lightning Bolts, heal or shield their allies (interrupt
  them!); beasts rend, poison or enrage at half health; brutes cripple you; big creatures stomp the ground after a
  warning (step away). The same creature always has the same ability, so you can learn them.
- **Heroic Champions.** About one elite in five is a champion: bigger, tougher, harder-hitting, with two abilities.
  Each one killed gives every Hero an Emblem of Heroism.

## 2026-12-29: Tempest of Steel and Fel Tempest brought down

- **The Tempest of Steel and the Fel Tempest together dealt over four times what a pair of runes should** (about 327K
  a second on 4 training dummies, the Steel Cyclone alone nearly half of it). Our numbers had the cyclones and storms
  far weaker than they are: with two weapons, Windfury and plenty of Rage, Cleave whips nearly every cut and
  Whirlwind comes round much more often, and the Fel Storms had been switched off in game when the runes were last
  measured. The pair now lands near 75K on that pack, with each rune's own effects and the abilities it names close
  together on the meter:
- **Tempest of Steel:** Steel Cyclone 90% less damage, Whirlwind 43% less, the rest of your damage no longer raised
  (it was tripled, and with the Fel Tempest bound that tripled both kits).
- **Fel Tempest:** Fel Storm 74% less damage, Blade Dance 54% less, the rest of your damage no longer raised (it was
  nearly doubled).

## 2026-12-29: Heroic gear upgrades up to item level 150

- **Upgrading Heroic Dungeon gear is worth it now.** Each upgrade adds 3 or 4 item levels instead of 2, so a piece goes
  from item level 120 at 0/8 to **150 at 8/8** (was 136): 124, 128, 131, 135, 139, 143, 146, 150. Pieces you already
  upgraded rise to their rank's new item level by themselves, with their stats. The Emblem costs are unchanged.

## 2026-12-28: Tanks are mortal again, Holy Nova halved, Spirit Bomb heals

- **Defensive talents no longer stack by name.** Many classes share a defensive talent's name (Toughness in five
  trees, Anticipation and Deflection in four, Thick Hide in two), and a Hero could roll every copy. You now hold one
  talent of each such name (dodge, parry, block, armor, health, Stamina or "less damage taken" talents). If you held
  two or more, the extra copies are removed when you log in and you roll new talents in their place.
- **Dodge, parry and block: 15% passive, more through play** (was 25%). What you have passively (base chance,
  Agility, Defense, gear, talents) gives at most 15% of each. Abilities and procs (Shield Block, Holy Shield, Evasion,
  a dodge trinket) still add on top.
- **Stacked damage reduction counts for less.** Against creatures, "% less damage taken" effects multiplied together
  count in full up to 15% and a third past that (was 20% and half): 40% stacked now counts 23% (was 30%).
- **Tank runes heal and shield you less.** Their damage and threat are unchanged. Your own healing and shields from
  them now cover about a seventh of what you take, not most of it: Black Covenant 35% less, Echoing Thunder 81% less,
  Infernal Bastion 26% less, Iron Reckoning 83% less, Primal Worldwarden 71% less, Red Communion 81% less, Soul
  Reliquary 83% less, Sworn Aegis 75% less, Ursoc's Champion 68% less. The Runes window shows the new share when you
  hover a rune.
- **Infernal Bastion:** each Ember makes you take 1% less damage (was 2%), 1.5% with Blazing Bastion (was 2.25%).
- **What it adds up to:** a typical tank now takes about half of what a damage dealer takes in the same spot, and
  without a healer falls to a boss or a pack in about 15 to 25 seconds (a damage dealer: about 5). A healer keeps
  them up, but has to work for it.
- **Holy Nova deals and heals half as much**, every rank (spell power's part too). Its heal no longer counts as a
  direct heal: it sets off no "when you heal" or "when you critically heal" effects (Divine Aegis, Inspiration, the
  Seraphic Form's Radiance...) and Fireforged direct-healing effects no longer raise it.
- **Spirit Bomb heals as it should.** Frailty healed you only from your swings and the abilities you cast yourself;
  Spirit Bomb's own blast, your runes' strikes, Immolation Aura's burning and other procs never healed. Now every hit
  you land on a marked enemy heals you for 8% of its damage. The heal shows as "Frailty".
- Client patch: update it (Holy Nova's and the Embers' tooltips).
- **The Fel Tempest spawns its storms again**, and the **Fel Barrage** fires from Eye Beam and Chaos Strike again (a fix:
  an update to the Demon Hunter's spells kept switching them off; it can't anymore). Demon's Bite and Chaos Strike
  get their rune tier and option hits back with it.

## 2026-12-28: Transmogrify anything you have collected, in a new window

- **No more armor or weapon limits on transmog.** Any look you have collected now fits any piece of its kind: plate on
  cloth, cloth on plate, a sword's look on a staff, a one-hander's on a two-hander, a dagger's on a polearm, a bow's on
  a wand or a gun, a shield's or an off-hand book's on an off-hand weapon (and the other way round), fishing poles too.
  Quality, class, race, level, skill and faction no longer matter: if it's in your collection, you can wear its look.
  Looks still stay with their kind of piece (a helm's look on a helm, a cloak's on a cloak, melee on melee weapons,
  ranged on ranged).
- **A new Transmogrify window.** Talking to the Transmogrifier (or typing `.transmog portable`) opens a full window in
  place of the old menu: your character in the middle with every slot around it, your collected looks on the right
  shown on your own character (search them, filter them by where they come from, press Tab over one to cycle the
  items that share it), the game's item sets with how many pieces you have, and your outfits. Pick looks for as many
  slots as you like, see them on your character, undo any of them, then Apply them all at once with the full cost
  shown first. Hide a slot with the first look in its list.
- **Outfits are free.** Save up to 20 outfits a character, rename or delete them, and put one on with a click (then
  Apply). Walking away from the Transmogrifier closes the window.

## 2026-12-28: Every rune into one band, healing lowered

- **Every Legendary Rune brought into one tight band.** Runes that fell behind the ones tuned in game hit much harder
  now, most two to four times as hard, and the few far ahead come down a little. Runes for one enemy, runes for packs
  and runes for both each sit close together, and with two runes bound a damage dealer lands near the Shaman pairs tuned
  a few days ago. Tanks are unchanged; healers, below. Inside each rune, its own effects and the abilities it names stay
  close on the meter. The changes by class (damage of the rune's strongest build, on one enemy and on a pack):
- **Paladin:** The Final Verdict 276% more damage (292% more on a pack), the Radiant Blade 181% more damage (203% more
  on a pack), the Exorcist 225% more damage (287% more on a pack).
- **Priest:** The Hollow Congregation 208% more damage (182% more on a pack), the Thousand Whispers 121% more damage
  (137% more on a pack), the Penitent Flame 204% more damage, the Void Knight 239% more damage (272% more on a pack).
- **Shaman:** The Stormreaver's own strikes (Discharge, Thunderbomb and the rest) deal 58% more. The Forgebrand's Quench
  now makes Lava Lash 20% stronger for each Brand it strikes (was 50%): Lava Lash alone was over two thirds of the rune;
  the pair of the two deals about 6% more than before. The Gathering Squall's own lightning deals over three times as
  much (Lightning Bolt and Chain Lightning as they are). The Stormbound Conduit, the Magma Heart and the Kindled Effigy
  are unchanged.
- **Monk:** The Rising Dragon 200% more damage, the Spirit Triad 134% more damage (146% more on a pack).
- **Mage:** The Shattered Sun 121% more damage (166% more on a pack), Arcane Mind 52% more damage (182% more on a pack),
  the Splintered Crown 179% more damage (208% more on a pack), Arctic Ascension 202% more damage (173% more on a pack),
  the Flame Speaker 117% more damage (127% more on a pack), Phoenix Wake 300% more damage, Astral Horizon 124% more
  damage (150% more on a pack), the Spellblade 192% more damage.
- **Rogue:** The Spectral Blade 200% more damage, the Veilblade 210% more damage (312% more on a pack), the Venomweaver
  34% more damage (67% more on a pack), the Scarlet Craving 200% more damage.
- **Hunter:** The Wild Hunt 178% more damage, Trueshot 254% more damage, the Coiled Serpent 264% more damage (244% more
  on a pack), the Wildfire Trapper 290% more damage (263% more on a pack), the Raptor Pack 191% more damage (207% more
  on a pack).
- **Druid:** Elune's Guardian 176% more damage (198% more on a pack), Astral Convergence 206% more damage (226% more on
  a pack), Ember's Wrath 266% more damage (286% more on a pack), Whitefang 306% more damage (374% more on a pack), the
  Thornstorm 186% more damage (168% more on a pack).
- **Death Knight:** Howling North 158% more damage (218% more on a pack), the Festering Host 104% more damage (191% more
  on a pack), the Deathcaller 165% more damage, the Plaguefield 163% more damage (179% more on a pack).
- **Warlock:** The Hungering Rift 119% more damage (151% more on a pack), the Ashen Pyre 152% more damage (168% more on
  a pack), the Infernal Legion 201% more damage (224% more on a pack), the Soul Harvest 114% more damage (141% more on a
  pack).
- **Warrior:** The Crimson Tempo 140% more damage, the Condemned 364% more damage (432% more on a pack), the Tempest of
  Steel 210% more damage (250% more on a pack).
- **Demon Hunter:** The Returning Glaive 171% more damage (157% more on a pack), the Fel Barrage 170% more damage (180%
  more on a pack), the Fel Tempest 146% more damage (160% more on a pack).
- **The Duelist no longer makes Sinister Strike, Eviscerate, Fire Blast or Arcane Shot stronger** (a fix: it had come
  back with the rebalance of December 25). Its own Pistol Shot, Broadside and Grapeshot carry it, and it deals 257% more
  damage (292% more on a pack).
- **Healing lowered across the board, so keeping a reckless tank alive takes real effort.** With two healer runes bound,
  a healer now heals about 4,700 to 5,700 a second (shields counted), and one healer rune with a damage rune less. Every
  healer rune adds about the same on top of your own heals: The Sanctified Paragon's healing 43% less (its Merciful
  Ground heals and its Shelter shields for a quarter of what they did; its damage is unchanged), the Silver Aegis 45%
  less (its Silver Wards and Silver Nova far smaller), the Seraphic Form 42% less, the Wandering Mist 42% less, the
  Wellspring 40% less, the Evergrove 35% less, Guiding Light 34% less, the Rising Tide 34% less, Scarlet Benediction 34%
  less, the Dawnbound Crusader 12% less, the Crane's Teachings 7% less. A healer rune no longer makes your other heals
  stronger, and the heals a few runes name are now a little weaker with them (the Seraphic Form's 13% weaker, the Silver
  Aegis's Penance 14%, Scarlet Benediction's 28%).
- **The Seraphic Form needs only Guardian Spirit now.** Tree of Life is no longer part of the rune: it stays your own
  ability while the rune is bound (its look button is gone, and the seraph always wears its wings).
- **The Spellblade's Shadow and Holy Spellstrikes heal half as much.** The **Runes of Enhancement's** extra strikes and
  Rune Mend no longer grow with the Wild Hunt bound (a fix: they took its strength, over three times as much).

## 2026-12-26: The Stormbound Conduit's own lightning carries it

- **The Stormbound Conduit's damage leans on its own lightning**, at the same total: Lightning Bolt, Chain Lightning,
  Earth Shock and Stormstrike no longer take its 8% bonus (they deal what they do without the rune), and Fulmination,
  Reflux and the arcs deal 6% more in their place. Ball Lightning's orbs burst for 110% of your power (was 100%).
- **The Stormbound Conduit hits far harder: everything it does deals two and a half times as much.** Its own
  lightning (Fulmination, Ball Lightning, Reflux, the arcs) 2.5 times, and with it bound Chain Lightning deals 5.1 times
  its damage, Lightning Bolt 3.75 times and Earth Shock 2.5 times, Lightning Overload's copies included. Fulmination
  strikes for 32% of your power a charge (was 40%), and Ball Lightning's orbs burst for 85% (was 110%).
- **The Magma Heart and the Kindled Effigy hit much harder, their lines closer together.** With either bound, Lava
  Burst deals 2.5 times its damage and Flame Shock 3 times; the Effigy Bolt deals 4 times as much, Lava Bolt 1.5 times
  and Lava Pool 4.8 times. Then everything the two runes touch deals 25% more on top, twice (56% in all): Eruption, Effigy Nova and their
  other strikes, and the Lightning Bolt and Chain Lightning the Magma Heart names.
- **The Stormreaver and the Forgebrand hit much harder, their lines closer together.** With the Forgebrand bound, Lava
  Lash deals 4 times as much and Flame Shock 3 times; Molten Wound and Thunderbomb deal 50% more. Then everything the
  two runes touch deals three times as much: Discharge, Forge Burst, Molten Wound, Thunderbomb and their other strikes,
  Stormstrike, Lava Lash and Flame Shock.
- **Sword and Board refreshes Shield Slam again.** When Devastate or Revenge triggers it, Shield Slam's cooldown
  is reset (it no longer resets Shield of Righteousness instead) and your next Shield Slam costs no Rage.
- **Refocus** (the Hunter's item effect) resets Aimed Shot and Multi-Shot again.
- **The Zereth Overseer looks like itself again:** its underside is no longer solid black (the carved golden bowl
  and the glow beneath it show), and its thrusters stream soft, translucent golden plumes that shimmer as they flow
  back and fade out behind it, faint sparks drifting in them (no longer a flat sheet with hard edges).

## 2026-12-25: The Shaman runes reworked, three new Shaman runes, every rune rebalanced

- **The Shaman's Legendary Runes, reworked, and three new ones:** two fire runes (the Magma Heart for packs, the new
  Kindled Effigy for one enemy), two lightning runes (the Stormbound Conduit for one enemy, the new Gathering Squall
  for packs), two melee runes (the Stormreaver's lightning and the new Forgebrand's fire), two healers (the Wellspring
  for the tank, the Rising Tide for the group) and a tank (the Primal Worldwarden). Pairs that work: the Conduit and
  the Stormreaver, the Magma Heart and the Gathering Squall, the Stormreaver and the Forgebrand, the Magma Heart and
  the Kindled Effigy, the Wellspring and the Rising Tide.
- **The Stormbound Conduit is reworked: you are the battery.** Stormstrike now adds 3 charges, so melee shamans can
  play it; Chain Lightning adds 1 for each enemy it hits. Fulmination hits much harder: 40% of your power a charge,
  10% stronger for each charge released. Lightning Bolt's small arc and Static Field are gone. Ball Lightning now
  rides Fulmination: an orb for every 3 charges released, bursting on the enemies around your target. Forked
  Conduit makes Chain Lightning jump to 2 more enemies and strike each for 200% of your power. Galvanize is 4% a
  charge (was 3%). New: Grounded Current, Stormstrike adds 5 charges.
- **The Stormreaver is reworked into pure lightning** and needs only Stormstrike (Lava Lash's half moves to the new
  Forgebrand). While Stormstrike charges you, every melee hit, your swings included, looses a Discharge, and every
  Discharge arcs to 2 more enemies. Molten Charge, Magma Surge, Eruption, Magma Breaker, White-Hot, Hot Hand and Tempo
  are gone. New options: Chain Discharge (the arcs reach every enemy nearby), Rolling Thunder (Discharges on the same
  enemy grow up to 80% stronger), Crackling Blade (Stormstrike also strikes with lightning, twice as hard when
  free), Long Charge (a 20 sec charge, slower Discharges that deal 80% more) and Quickened Bolt (instant, stronger
  Lightning Bolts that discharge too). Thunderbomb deals 150% of weapon damage, Thunderhead's blast 200% of attack
  power, and Overcharge's chance is 50%. The two runes still play well together: every Stormstrike charges the
  Conduit.
- **New Legendary Rune: the Forgebrand** (Shaman, melee damage), the fire half of the old Stormreaver: your melee
  swings brand their target (up to 5 Brands) and Flame Shock gives 2; Lava Lash bursts the Brands for 30% of your
  attack power each as Fire, sparks leap to nearby enemies and burst their Brands too, and a burst of 5 leaves a
  Molten Wound. Its options spread the sparks and fire through a pack, forge a bigger burst on one enemy (every burst
  wounding, up to 7 Brands and a wound two and a half times as strong, or Lava Lash 50% stronger for each Brand), or
  change its rhythm; Storm and Forge lets your Nature spells and the Stormreaver's Discharges brand as well.
- **The Magma Heart's eruption options are three different bursts:** Aftershock erupts again for 35% (was 32%) and
  shows as Eruption on the meter; new Seismic Eruption (in Violent Eruption's place) reaches 12 yards and deals 10%
  more for each enemy it strikes; Molten Core stays the one-target burst. Conductive Pool also makes Chain Lightning
  deal 30% more to enemies in the pool, and Smoldering Core adds up to 2 Magma a second (was 1).
- **New Legendary Rune: the Kindled Effigy** (Shaman, ranged damage), the single-target fire half of the Magma Heart:
  Searing Totem becomes the Kindled Effigy, a fire totem that hurls an Effigy Bolt at your target every 2 sec. Your
  Fire hits stoke its Heat (up to 10, Lava Burst 3 at once), each Heat making its bolts 10% stronger; at 10 Heat your
  Lava Burst makes it hurl a Lava Bolt too. The Heat cools when you stop feeding it. Its options carry the fire to a
  pack (splashing bolts, a second bolt three times as strong that spreads your Flame Shock, or a nova), burn one
  enemy harder (15 Heat, branding bolts, or a stronger Lava Burst and Lava Bolt), or change how the Heat rises and
  cools; Walking Flame makes the Effigy follow you. No new button: it takes Searing Totem's place.
- **New Legendary Rune: the Gathering Squall** (Shaman, ranged damage), the AoE lightning half of the Stormbound
  Conduit: your Lightning Bolt and Chain Lightning gather a storm cloud over the enemy they hit and add Static (up to
  10; Lightning Bolt 2, each enemy Chain Lightning hits 1). Once every 2 sec for every 2 Static, the Squall strikes
  every enemy within 10 yards of its enemy for 5% of your Nature spell power, by itself, while you keep casting. It
  uses no Shock, so it pairs freely with the Magma Heart. Its options widen the storm over a pack (15 yards, forking
  strikes, or a Downpour that makes Chain Lightning jump farther and soak the enemies it reaches), make it rage on one
  enemy (its own enemy struck harder, up to 14 Static, or thunderous Lightning Bolts), or change how the Static holds
  (slow to fade, a smaller storm that strikes twice as often, or instant casts from the storm). No new button.
- **The Wellspring is reworked into the tank's guardian spring** and no longer needs Riptide: Healing Wave, Lesser
  Healing Wave or Riptide places it on your target. Every heal of yours on them fills it with 100% of the heal,
  overhealing included, up to 600% of your spell power. When they fall below 40% health it bursts onto them (Spring
  Burst, once every 10 sec, only as much as they are missing; the rest stays), or Chain Heal on them pours it into
  Chain Heal's other targets. Chain Heal's 20% bonus on them and the Riptide charge are gone. Its options shape the
  pour (Tidal Shelter, Renewing Current, or the new Wide Spring: the pour reaches 2 more injured allies), the burst
  (Deep Current at 50% health and 20% stronger, Concentrated Current 50% stronger, or Still Waters: your heals on the
  tank 20% stronger) and the spring (Lasting Spring holds 50% more; Ebb and Flow gives back half of what a burst or
  pour spent; Overflow 50%).
- **The Rising Tide's surge answers the damage**: it now also surges by itself the first time 3 allies near the
  Tidewell fall below 60% health while the Tide is at least half full (the totem stays and fills again). The Tide
  stores 100% of your heals (Healing Wave 200%) up to 1200% of your spell power, so the surge stops spilling into full
  health bars. New options: Full Tide (a surge from 75% full heals 25% more and gives 3% mana) and High Water (holds
  2400% and surges 30% stronger, but only when you let it). Rooted Spring moves to the third slot; Tidal Recall makes
  a recalled surge 20% stronger; Lingering Swell 30%; Living Tide 300%; Wave Anchor 400%. Spring Tide and Deep Well
  are gone.
- **The Primal Worldwarden's totem walks in front of you**, between you and your target, so its commands and Lava
  Lash's magma line reach the pack without Place Worldheart (now optional). Winter Command 10%, Wide Communion 2% an
  enemy (10% at most), Flame Dominion heals 9% plus 2% an enemy, Stoneblood Lash 5%, Emberline Ward 1% a second (6%
  at most), and Rippling Commands' window is 8 sec.
- **Your options are reset once for the Stormbound Conduit, the Stormreaver, the Magma Heart, the Wellspring, the
  Rising Tide and the Primal Worldwarden** (Rune I and Rune II): the runes stay bound; choose their options again.
- **A rune never weakens the abilities it is built around.** The abilities a rune names (the Magma Heart's Lava
  Burst, the Conduit's Lightning Bolt, Arcane Mind's Arcane Blast) now always hit at least as hard as they do with no
  rune; before, a strong rune could hold them up to 30% below that. Strong runes are kept in line by their own
  effects instead.
- **Every rune is rebalanced** with that rule. The runes that held their abilities down hit harder now, about: Arcane
  Mind, Astral Horizon and the Splintered Crown 30% more on one enemy (15-30% on a pack), the Ashen Pyre and the
  Penitent Flame 25%, Elune's Guardian, the Infernal Legion, Scarlet Craving and Spirit Triad 15-20%, the Magma
  Heart, the Shattered Sun and the Flame Speaker 15%; the Scarlet Benediction and the Wellspring heal 15-20% more, the
  Seraphic Form 10%. Ember's Wrath deals about 30% more (melee hybrids are now tuned on a melee's sheet, not one with
  spell power as well), and the Stormreaver and the Stormbound Conduit, reworked above, about 80% and 30% more on one
  enemy.
- **Two runes whose spells share a name keep their own tuning:** the Magma Heart's eruption no longer drops to the
  Stormreaver's tuning (45% weaker) when both are bound, and the same for the other runes' "Eruption" and "Shatter".
  **The Spellblade's** Nature, Shadow and Holy strikes and heals take its own tuning, not the Void Knight's (they hit
  about 40% softer than planned). **Arctic Ascension:** the Glacial Guardian's Shatter now takes the rune's tuning
  like its other spells (it hit about four times harder than planned); with Frostbolt back at full strength the rune
  still deals a little more overall.

## 2026-12-24: Legendary Runes, three choices a slot

- **Every Legendary Rune now offers three options a slot** (was five): the strongest three of each, reworked where
  needed and tuned so a slot's three are close. Each slot has one job: packs, a single enemy and how the rune plays
  for runes that do both; burst, sustained and how it plays for single-target runes; group healing, single-target
  healing and how it plays for healers; many enemies, one big enemy and how it plays for tanks. Every rune's builds
  are rewritten.
- **Your rune options are reset once** (Rune I and Rune II): your runes stay bound; choose your options again.
- **The Duelist is reworked.** Pistol Shot (Arcane Shot's place) is always usable: 40 Energy, 500% of attack power
  and a combo point. Every combo point you gain has a 15% chance to fire a Pistol Shot on its own. Every finisher,
  any rune's, loads a Round in the Chamber per combo point, up to 15; Broadside (Rapid Fire's place, 10 sec) fires
  them as cannonballs of 120% of attack power at nearby enemies, and is no longer a finisher. Sabre Slash and Opening
  Shot are gone.
- **The Sanctified Paragon is now a tank and healer rune.** Its aura always deals damage. Bulwark of the Paragon:
  each enemy in it makes you take 2% less Physical damage, up to 10%. Merciful Ground heals your party in it.
  Paragon's Mercy: Consecration on a party member places the aura on them for up to 20 sec (once a minute), healing
  everyone around them 25% less.
- **Dawnbound Crusader** is healer only. **Radiant Blade** does both packs and single target (the Lance build in its
  single-target slot). **Ember's Wrath:** the kindled Claw also lays a Cinder Wound 50% stronger than a fresh one.
  **Astral Horizon:** Focused Barrage is back. **Fel Tempest:** each Fel Storm strike deals 9.75% of attack power
  again (was 2.44%). **Festering Host:** the feast's disease volley only infects enemies without your diseases.
  **Red Communion** gains Blood Chain, **Sworn Aegis** Shared Aegis. **Veilblade:** Crimson Tempest's bleed on its
  own target is smaller; Secret Technique's copies carry the area damage.
- **Every rune is rebalanced** against the others.
- **Two runes, one ability:** when a bound rune tunes an ability (the Spectral Blade's Eviscerate), the other rune's
  general bonus no longer lifts it past that. The Duelist kept Eviscerate at 2.26 times; it no longer boosts
  Eviscerate, Fire Blast or Arcane Shot, and its own Pistol Shot and Broadside carry it instead.
- **New Heroes start together:** every Alliance Hero now begins in Northshire Valley and every Horde Hero in the
  Valley of Trials, where portals lead to your faction's other starting areas (and one in each leads back).
- **Sunstrider Isle's quests** are open to every Horde race, not only Blood Elves (Thirst Unending still needs
  Arcane Torrent).
- **Healing Training Dummies** take heals: they read Immune before.
- **Progenitor's Guise:** the mantle's glow animates again (it stood still after the last fix).
- **New: Emberforge Meter**, a damage meter for you and your group: Damage Done, DPS, Healing Done and Damage Taken
  for the current fight, the last 10 and Overall, a breakdown of every ability (click a name) and reports to chat.
  Pets and totems count for their owner. `/meters` shows or hides it.
- **Emberforge Meter, reworked:** bigger, clearer text and brighter bars; 27 modes in a menu that opens on hover
  (healing taken, absorbs, interrupts, dispels, deaths with their last hits, buff uptime and more); as many windows as
  you like (`/meters new`), dragged from anywhere and snapped together; a full breakdown with targets and per-hit
  detail; and a settings window (`/meters`, or the cog on its title bar). Clearing the fights asks nothing.
- **Emberforge Meter, easier to read and yours to style:** darker bars with white outlined text by default and more
  room for the fight's name; new Bars and Text settings pages with a live preview (bar opacity, brightness,
  saturation, thickness, spacing, texture and colours; fonts, size, bold, italic, outline, shadow and colours); a
  live tooltip like the popular meters' (Shift: every spell, Ctrl: every target); joined meters resize together.
- **New flying mount, the Zereth Overseer:** a golden Progenitor construct with a seat in its open top, its thrusters
  trailing fire. It is in the Collections window's Mounts tab, with its preview.

## 2026-12-23: Rogue damage, Veilblade and heroic dungeons

- **Dawn Vow no longer stays on you forever.** It leaves once its Dawnbound Crusader logs out, swears another vow
  or unbinds the rune, and the vows already stuck go on their own. The echoes' heals now gain from your healing
  bonuses.
- **A cooldown cut by more than it has left now ends cleanly,** the ability usable at once. It may be what left
  some abilities unpressable until `.cooldown`.
- **The elemental invasions spawn again** in Un'Goro Crater, Winterspring, Azshara and Silithus. Each boss returns
  2 to 3 days after it falls.
- **Conjured Mana Pie can be eaten from level 55,** the level Conjure Refreshment is learned (it needed level 74).
- **Master Demonologist works:** your demon and you get its bonus. Demonic Knowledge works too.
- **The rune panel shows each option's current text.** Some runes, among them the Coiled Serpent, still showed
  options from before their rework: Lingering Toxin keeps your Venom 8 sec after Serpent Sting ends, and doesn't
  let Scorpid Sting stay with it.
- **Arrows and bullets no longer sell to vendors.** Your ammo is refilled for free, so selling it made endless gold.
- **Healing Training Dummies can be healed.** Healing one used to heal you instead. Party and raid heals reach them too.
- **Crimson Tempest's bleed deals damage again,** as do the bleeds and damage over time of a few other runes that
  had gone silent. Its tooltip now shows exactly how much each tick deals.
- **Progenitor's Guise:** the hood's face now glows and fades out as it does on retail (it was a dark grey sheet),
  and the vest's raised plates now show, larger and lower on the chest. They come with the Progenitor's Grips.
- **Progenitor's Guise:** the mantle's golden glow now fades out toward its top instead of ending in a hard edge,
  and the spikes on the plates no longer come apart while you move.
- **Nightmantle is now the Rune of the Scarlet Craving.** Each different bleed you have on an enemy makes all your
  bleeds on it deal 15% more, and your rune tracker shows how many are on your target. Shadow Dance becomes Bloody
  Dosage (1 minute cooldown): for 10 seconds, the poisons you apply land as bleeds instead, in red. Deadly Poison
  bleeds as it would poison; Instant and Wound Poison's hit bleeds over 4 seconds. Each one counts as a bleed of
  yours, Envenom still eats your bleeding Deadly Poison, and with the Venomweaver they still build Toxin. Shadow
  Ambush is gone: Ambush is your own again. It has fifteen new options, all about bleeds, and your old
  picks are cleared so you can choose again. It also has new art.
- **Veilblade: Shadow Stalker is now Predator's Fury.** It still gives 15% more damage for 15 seconds from any side,
  but no longer lets you use Ambush, Garrote or Premeditation out of Stealth. Stalker's Opportunity is now
  Predator's Opportunity.
- **Two runes no longer weaken each other's abilities.** With two runes bound, an ability one rune boosted could
  fall to the other rune's lower number: Spectral Blade's Eviscerate (and the phantom that repeats it) dropped to a
  third with the Nightmantle (now the Scarlet Craving) beside it. Each ability now takes the better of the two.
- **Rogue damage evened out.** The strongest sources come down and the weakest go up, so no one ability
  carries a Rogue's damage:
  - Builders (Sinister Strike, Backstab, Hemorrhage, Ghostly Strike, Mutilate) and Envenom deal 50% more.
  - Secret Technique's strikes deal 50% of the finisher's hit (was 100%; Fan of Blades 60%, was 120%), and
    Veiled Rupture 50% of Rupture's bleed. Sweeping Shadows and Death from Every Direction strike for 30% (was 50%).
  - Crimson Crescendo bleeds for 50% (was 30%).
- **Crimson Tempest's bleed comes from every finisher.** With the option, each finisher you use (Eviscerate,
  Envenom, Rupture, Crimson Tempest itself...) lays 1 stack a combo point on its target, lasting 6 sec at 1 point up
  to 14 sec at 5. Since it now stays up, each stack bleeds for 20% of your attack power every 2 sec. Crimson Tempest
  itself still gives the attack speed, and its tooltip lists the bleed's damage and the attack speed's time per combo
  point.
  - Spectral Blade's phantom sweeps the other enemies for 15% of its strike (was 40%; Shadow Cleave 20%, was 50%).
  - Venomweaver's Toxin Burst deals 25% of your attack power a Toxin (was 40%).
  - Nightmantle's Shadow Clones repeat your attacks for 35% (was 85%; Mirror Edge 55%, Executioner's Shade 65%),
    and the first clone's Ambush for 140% (was 240%).
- **Rogue abilities deal four times the damage** (a 300% increase): Sinister Strike, Backstab, Mutilate, Eviscerate,
  Envenom, Rupture, Fan of Knives and every other Rogue ability, their bleeds and poisons included. Runes are not
  part of it.
- **Rune of the Veilblade, much stronger.** Secret Technique's strikes now deal 100% of your finisher's hit to each
  enemy ahead (was 50%; Fan of Blades 120%), Rupture leaves them 100% of its bleed, and its other effects take their
  share of your hit as it lands. Crimson Tempest bleeds for 60% of your attack power a stack every 2 sec (was 3%),
  and during Secret Technique it lands on the enemies ahead at full stacks.
- **Runes no longer get the Rogue boost.** The 300% made every rune that copies a Rogue ability's hit four times as
  strong (Spectral Blade's Phantom Strike above all): they are back to their own numbers, and runes' own Rogue
  spells (Sabre Slash, Venomweaver's strikes) no longer get it either.
- **Your talents work on the Veilblade's abilities.** Elusiveness shortens Shadow Stalker's cooldown, and Master of
  Subtlety and Overkill trigger from it as from Stealth. Improved Slice and Dice, the Glyph of Slice and Dice and
  set bonuses lengthen Crimson Haste, and Cut to the Chase renews it.
- **Relentless Strikes and Energy Burst work on every finisher**: Crimson Tempest, Spinning Crane Kick and the
  Demon Hunter's finishers too, not only the Rogue's own.
- **Heroic dungeons:** every enemy and boss has 30% less health. Their damage is unchanged.
- **Rune of the Spectral Blade:** the phantom strikes for 70% of Eviscerate's damage (was 360%), and it no longer
  makes your Energy regenerate faster (Phantom Rush is gone; Fatal Opening now only quickens the phantom).
- **Rune of the Veilblade:** Secret Technique lasts 15 sec (was 30). Crimson Tempest's bleed now lasts longer per
  combo point, 6 sec at 1 point up to 14 sec at 5 (was 10 sec at any), and its tooltip lists each combo point as
  Rupture's does. Shadow Stalker can be used in Cat Form, and in Cat Form Claw, Rake, Shred, Mangle, Ravage and
  Pounce count as generators, Rip, Ferocious Bite, Maim and Savage Roar as finishers.
- **Vitality** makes your Energy regenerate up to 60% faster (20/40/60% by rank, was 8/16/25%), so no rune is
  required for an Energy build.
- **Vigor** gives 50 more maximum Energy (40, plus 10 from its glyph, which you already get with it), up from 20.
- **Deep Wounds** deals 50% less damage. Heroes crit with so many abilities that its bleed never fell off.

## 2026-12-22: Tanks, Howling North, Item Upgrade window and dagger abilities

- **Poisons and weapon enchants on freshly looted gear:** clicking Okay on "Performing this action will make this item
  non-tradeable" did nothing, so nothing could be applied to an item still in its group trade window. Fixed (an
  Emberforge addon was blocking the game's own confirmation).

- **Character stats show where they come from.** Mouse over a stat in the character window's stat column to see how
  much of it comes from your talents, your runes, your gear's effects, your buffs, your stances and forms, and other
  passives. Armor and Defense show the whole picture: how much physical damage your armor stops, how much less
  physical and spell damage each source makes you take, and the total against creatures.

- **New rune: the Rune of the Veilblade** (Rogue, melee). Blade Flurry becomes Secret Technique: for 30 seconds
  your combo point generators give 5 combo points and your finishers strike up to 5 more enemies in front of you.
  Vanish becomes Shadow Stalker: for 15 seconds you deal 15% more damage and can use Ambush, Garrote and
  Premeditation without Stealth, from any side. Every combo point you spend brings both back 1 second sooner. Its
  fifteen options include Crimson Tempest, a stacking bleed finisher that also gives attack speed, in Slice and
  Dice's place.

- **Deep Wounds:** its bleed now comes only from single-target critical hits. Area abilities (Fel Storm, Steel
  Cyclone, Blade Dance, Immolation Aura and the like) put a bleed on every target they crit, and it was a third of
  such builds' damage on packs.

- **The Arcatraz:** the Arcatraz Defenders at the entrance now hurt the Protean Horrors as they should (fights between
  a dungeon's own creatures no longer ignore its scaling), and the Protean Horrors and Spawn hit half as hard.

- **Healing:** healer abilities and healer runes' heals are 30% weaker. Self-healing from tank and damage abilities,
  potions and shields are unchanged.

- **Rune abilities on your bars:** they no longer vanish from the action bars when you log in or the server
  restarts.

- **Progenitor's Guise:** the hood and mantle no longer render black, the pieces' textures no longer have holes,
  both shoulders carry the glowing wisp and it moves, and the set has its cloak (nine pieces now). The hood is
  its proper size, hides the ears, and its face has the white glow.

- **Tanks take more damage:** stacking "less damage taken" effects now has diminishing returns. The first 20%
  counts in full, anything past that counts at half (40% stacked becomes 30%). Armor now reduces physical damage
  by at most 65% instead of 75%. A well-geared tank should now actually need their healer.
- **Howling North:** 25% less damage across the board: the gale 5.25% of attack power a second (was 7%), the
  Howling Storm 30% a stack (was 40%), Frost Strike's wind 15% (was 20%), the frozen ground 7.5% (was 10%),
  Rimeblade 30% (was 40%), Winter's Return 30% (was 40%).
- **Item Upgrade:** the Upgrade button works again (it did nothing: its confirmation never opened). The window is
  redone in the style of retail's Item Upgrade frame (wider than tall), the rank list reads Level 1/8, 2/8 and so
  on without its text running into the item levels, and the Upgrade button is red when you can afford it (its
  label no longer vanishes on mouse-over).
- **Windows:** the warm glow at the top of the Emberforge windows fades out smoothly instead of ending in a hard
  edge.
- **Dagger abilities** (Backstab, Ambush, Mutilate and the like) work with a fist weapon too, and need it in your main
  hand: "Requires Fist Weapon, Dagger in Main Hand". One in the off hand no longer counts.
- **Evergrove:** Rejuvenation no longer seeks out the injured: every stack stays on the ally you cast it on.
  Swiftmend still sends a stack to an injured ally nearby; Far Seeking now makes that stack reach 30 yards (was 15)
  and heal 20% more.

## 2026-12-22: Heroic dungeon fixes

- **Heroic spells hit less hard:** heroic creatures' magic spells (anything armor doesn't reduce) now deal half of
  what they did. Heroic's damage boost was sized for melee hits, which your armor cuts down, so spells like Grand
  Warlock Nethekurse's Death Coil in the Shattered Halls were one-shotting Heroes in item level 120 gear. Physical
  attacks are unchanged.
- **Currency:** dungeon bosses no longer drop Badges of Justice or extra Emblems as loot. Heroic bosses give their
  Emblems of Heroism directly, as before (1 per boss, 3 for the last).

## 2026-12-22: Evergrove and Rising Tide fixes

- **Evergrove:** a first Rejuvenation now always stays on the ally you cast it on, however healthy they are; only the
  extra stacks seek out the injured.
- **Evergrove:** the Second, Third and Fourth Rejuvenations no longer count your healing bonuses twice.
- **Rising Tide:** heals over time store only what they actually heal as Tide (overhealing from their ticks no longer
  fills it; Overflow still counts it).

## 2026-12-22: The Progenitor's Guise

- A new cosmetic armor set, the Progenitor's Guise: a hood, mantle and leather armor with glowing gold plates, in six
  colours. Game Masters can hand it out for now.

## 2026-12-22: Fel Storm and Steel Cyclone cut by 75%

- **Fel Tempest:** each Fel Storm strike now deals 2.44% of attack power (was 9.75%).
- **Tempest of Steel:** each Steel Cyclone cut now deals 11.25% of attack power (was 45%).

## 2026-12-22: Rune panel never blank

- If the Legendary Runes panel fails to draw a page, it now shows the list of runes instead of a blank screen, and
  says what went wrong in the chat (please send that line in if you see it).

## 2026-12-22: Elune's Guardian toned down again

- Owls dive for 50% of the Starfire's damage (was 75%), and hit nearby enemies for 12% of that (was 15%; Silver Wings
  16%, was 20%). Twin Moons' extra owl 35% (was 50%). About 15% less on one enemy and about 25% less on a pack.

## 2026-12-21: Splintered Crown and Moonfrost buffed

- **Splintered Crown:** Frostbolt's Icicles strike for 30% of the Frostbolt's damage each (was 20%), the crown's
  Icicles for 36% of your power each (was 27%), and their shatters hit nearby enemies for 10% (was 5%). Shard Volley's
  Icicles 14% (was 10%), Splitting Bolt's 30% (was 20%), Frozen Field 8% a second (was 6%).
- **Shattered Sun:** Moonfrost strikes for 40% of the hit (was 30%; Deep Dusk 60%, was 45%).

## 2026-12-21: Rune abilities stay replaced

- A Legendary Rune's abilities stay in place of the ones they replace when you learn a new rank or pick one up from
  the Wildcard: Arctic Ascension's Glacial Storm, Glacial Guardian and Arctic Ascension no longer give their place
  back to Blizzard, Summon Water Elemental and Deep Freeze, and the same for every other rune.

## 2026-12-21: `[@mouse]` in ground-spell macros

- `/cast [@mouse] Death and Decay` now places the spell where your mouse points, the same as `[@cursor]`. Needs the
  updated Emberforge Engine.

## 2026-12-21: Rune balance: Venomweaver, Spectral Blade, Elune's Guardian, Festering Host

- **Venomweaver:** Envenom's Toxin Burst hits much harder and grows with every Toxin: 40% of attack power a Toxin
  instead of 31%, and each Toxin 10% stronger for every other one burst with it (120% more at 12). Nearby enemies'
  bursts go from 10% to 35% (Spreading Venom 25% to 60%). Venom Burst 10% to 15% of attack power, Poison Bomb 16% to
  22%. Assassin's Edge is now the burst window: each Rogue ability that lands fills the enemy's Toxin to 12, so every
  Envenom is a full burst, and discharges 6% of attack power a Toxin to every enemy within 8 yards.
- **Spectral Blade:** the phantom strikes for 360% of Eviscerate's damage instead of 290%, its sweep 40% instead of
  30% (Shadow Cleave 50%).
- **Elune's Guardian:** the owls' hits on nearby enemies are halved: 15% instead of 30% (Silver Wings 20% instead of
  35%). Their hit on their own target is unchanged.
- **Festering Host:** 25 Ghouls at most (a new one replaces the oldest), and their attacks deal 10% less.

## 2026-12-21: Heroic dungeon health halved

- Heroic dungeon enemies have half the health they had, elites about 1.5M; bosses less still, at least 7.5M. Their
  damage is unchanged.

## 2026-12-21: Queueing again as a group

- A full Dungeon Finder group can always queue for its next dungeon. Before, if the last run hadn't counted as finished
  (after a server restart, or after walking into another dungeon), the group was told "One or more party members do not
  meet the requirements" until it disbanded and reformed.

## 2026-12-21: Burning Crusade and Wrath caster weapons toned down

- Their spell power was far past what their item level allows (a Singing Dagger at item level 85 had 93 spell power).
  Their stats, and their Dungeon Scaled copies', are now capped by their item level, in line with Classic's caster
  weapons: that dagger now has about 46. Other Burning Crusade and Wrath gear far over its budget is trimmed too.

## 2026-12-21: The Oculus' drakes and Skadi's breath

- The Oculus: drake fights are back to how they were made. A drake's abilities hit as hard against the scaled-up
  enemies as they did at level 80, and enemies hit drakes as hard as they did there, by the drake's health.
- Utgarde Pinnacle: the frost Grauf breathes onto the floor during Skadi now hurts those standing in it.

## 2026-12-21: Skadi takes three harpoons

- In Utgarde Pinnacle, each harpoon that hits Grauf takes a third of his health, so three always bring Skadi down.

## 2026-12-21: Dungeon AoE much weaker

- Area and chain attacks in dungeons (Chain Lightning, Volatile Infection and the like) get a smaller share of the
  level 60 damage boost, and of Heroic's. A trash pack's area attacks hit each player for at most about one and a half
  of its melee swings.
- Burning Crusade and Wrath dungeon creatures' spells were still at their original level 70-80 damage; they now scale
  down like the creatures themselves. Volatile Infection in Utgarde Pinnacle goes from about 6K to about 1.5K (3K in
  Heroic).

## 2026-12-21: Walking out of a dungeon

- Walking out of a dungeon in a dungeon finder group no longer sends you to your hearthstone when you didn't queue
  from somewhere: you come out at the dungeon's entrance. If you did queue from somewhere, you still go back there.

## 2026-12-21: No dungeon entry requirements

- No dungeon asks for a key, quest or achievement to enter anymore, walking in or through the dungeon finder: the
  Burning Crusade heroics' keys (like the Flamewrought Key for Hellfire Citadel), the Caverns of Time attunements, and
  the Pit of Saron and Halls of Reflection quests.

## 2026-12-21: Gear balance pass

- Burning Crusade and Wrath gear (quest rewards included) had its green "Equip:" lines (spell power, attack power,
  ratings) left at level 80 amounts after the level squish. They now scale with the rest of the item: Victorious
  Spellblade, a level 53 quest dagger, goes from 209 spell power to 58.
- Dungeon gear has 20% more strength, agility, stamina, intellect and spirit. Pieces that were short on stats for their
  item level (like Naglering) are brought up to a full piece's worth first.
- The Satchel of Helpful Goods from the daily random dungeon gives better gear: item level 85 at level 60, between
  the Smoldering Adventurer's Cache and dungeon drops, and matching steps at lower levels.
- Smoldering Adventurer's Cache gear has 30% less stats, the pieces you already have included.

## 2026-12-21: Blackrock Depths' cell doors open freely

- The prison's Cell Doors in Blackrock Depths no longer need a Prison Cell Key.

## 2026-12-21: Radiant Blade's sword

- The sword the Rune of the Radiant Blade drives into the ground has a proper hilt now: polished gold crossguard and
  pommel and a leather grip, instead of the blocky brown pattern it showed.

## 2026-12-21: Both Lyceum Flame Keepers

- In Blackrock Depths' Lyceum, both Shadowforge Flame Keepers now spawn, so both braziers can be lit. Only one came up
  before.

## 2026-12-21: Totems for every race

- Races without totems of their own now get a faction default: Humans, Night Elves, Gnomes and Void Elves use the
  Dwarf totems, Undead and Blood Elves the Orc totems. Draenei, Tauren and Trolls keep their own.

## 2026-12-21: Bosses always drop their own loot

- A dungeon boss with items of its own now always drops at least one of them. Before, a world drop (like a random
  green) could count as its guaranteed piece instead.

## 2026-12-21: Level 60 dungeons are much harder

- With your whole group at level 60, dungeon enemies are far tougher: most elites have about 250K to 400K health,
  regular enemies less, and bosses about 800K to 1M (the toughest end bosses near 3M).
- They hit about four times as hard as before: most regular enemies and elites around 1,000 to 2,000 a swing (some
  hit harder), bosses around 3,000 to 5,000.
- **Heroic** is much tougher still: elites around 3M health and bosses 20M or more, hitting four times as hard as on
  Normal.

## 2026-12-21: Heroic Classic dungeons are open

- **Heroic Classic dungeons** are open at level 60. Queue for one in the Dungeon Finder (each dungeon, or Random
  Heroic), or set Dungeon Difficulty to Heroic and walk in. They're tuned for a full group of five, whatever your
  group's size.

## 2026-12-21: Dungeon and Raid Difficulty

- Fixed: **Dungeon Difficulty** and **Raid Difficulty** were missing from your portrait's right-click menu. They now
  show from level 60.

## 2026-12-21: Runic Enhancement Unlearning Scroll

- **Runic Enhancement Unlearning Scroll:** sold by the Keeper of the Ember for 7,500 Ember Sparks. Using it unbinds
  both of your current specialization's Legendary Runes and their modifiers, so you can choose new ones. It can't be
  used in combat, and it isn't used up if you have no rune bound.
- `.unbindrune` is now for Game Masters only. Before level 8 you can still unlearn a rune for free in the rune panel.

## 2026-12-20: The Keeper's Goods in the merchant window

- The Keeper of the Ember sells his goods in the normal merchant window, priced in Ember Sparks (they also show in
  your Currency tab).
- Each heirloom is bought once per account: buying one adds it to your collection ("[Heirloom] has been added to
  your collection."), and the Keeper stops offering it. Make more copies for free from the Collections window.

## 2026-12-20: Ground-spell macros

- Fixed: `/cast [@cursor]` macros placed the spell where you last clicked instead of where your mouse points.

## 2026-12-20: Restless Legion returns to the Festering Host

- **Restless Legion** is back in the Festering Host's Legion slot, in place of Ghoul Brute: Army of the Dead's
  cooldown is 4 min, 3 min with Night of the Dead rank 1 and 2 min with rank 2. If you had Ghoul Brute picked, you
  now have Restless Legion.
- Fixed: with Night of the Dead, the old 2 min option could leave Army of the Dead with no cooldown at all.

## 2026-12-20: Collections

- **A Collections window** (`/collections`, or set a key under Key Bindings, Project Emberforge) with four tabs:
  Mounts, Pets, Heirlooms and Appearances.
- **Mounts and Pets:** yours at the top, then every other one in the game, each alphabetical, with a search box. Pick
  one to see it, where it comes from, and summon it if it's yours.
- **Companion pets are now account-wide**, like mounts: one any of your characters learns, all of them know.
- **Heirlooms are now collected for your account.** Own one once (bought from the Keeper, in your bags or bank, or
  worn) and you can create a copy on any character from the Heirlooms tab, as many as you like: left-click it and it
  goes on if that slot is empty, otherwise into your bags.
- **Appearances:** every transmog look in the game by slot, shown on your own character. The ones you have come first;
  the rest are tinted blue. Items that look the same are one entry: hover it to see them all. You still change your
  looks at the Transmogrifier.

## 2026-12-20: The Keeper's goods, and your Emberforge currencies

- **The Keeper of the Ember now greets you with a choice.** *Tell me about Prestiging* opens the Prestige window as
  before; *Let me browse your goods* opens his shop.
- **The Keeper's shop sells for Emberspark:** a Titan Soul of Rested Experience for 500, and every heirloom (weapons,
  armor, trinkets and rings) for 5,000 each, so you can buy one heirloom a prestige if you save for it.
- **Your Currency tab** (character window) now lists your **Emberspark** and **Eyes of Unlearning** under Emberforge.
- **A new Prestige window.** Your rank, name and level now run across the top, with a level bar to 60, this run, your
  fastest run and the role lock. Below it: what you leave behind, what you carry forward, and what you earn, with the
  5,000 Emberspark for reaching 60 again up front.
- Runic Enhancements are no longer listed as coming to prestige: they have been cut.
- **The Prestige window and the Keeper's shop wear the Darkmoon Cards window's gold border and background**, with its
  panels and buttons.
- **Darkmoon Cards, tidied:** a specialization's description now sits beside its icon, its Activate / Unlock button
  sits at the top by its name instead of floating by the card slots, and the Leveling Rewards summary has its own line
  so the Eyes to claim no longer crowd it.

## 2026-12-20: See every rune, even with yours bound

- **View all runes** (top left of your rune's page) opens the full rune list, so you can read and preview any rune
  while yours stays bound. **Back to your rune** returns to your build.
- The rune page's **Diagnostics** and **How it works** buttons are gone.

## 2026-12-20: Ground spells in macros, and a tidier Classless list

- **Place ground spells from a macro, with no click.** `/cast [@cursor] Blizzard` drops it where your mouse points,
  `/cast [@player] Death and Decay` (or `@self`) at your feet, and `/cast [@target] Rain of Fire` under your target.
  Any unit works: `@focus`, `@mouseover`, `@party1`... Out of range or line of sight fails as a click there would;
  pointing at the sky leaves the targeting circle up to click. Needs the Emberforge Engine 0.40 (Lighting on in the
  launcher).
- **Classless: your abilities stay put.** By class, the classes are now listed A-Z by name, so a new roll no longer
  reshuffles them. Your **Capstone** has its own group at the very top, in both By class and A-Z.

## 2026-12-20: Fel Barrage rebuilt around Chaos Strike and Blade Dance

- **Fel Barrage is now a melee Havoc rune.** It no longer shares Throw Glaive with Returning Glaive. Chaos Strike
  hangs a Fel Glaive over its target, and Blade Dance's final strike hangs one over every enemy it hits. Each enemy
  holds up to 4 Glaives.
- **Cleaves count.** Chaos Cleave and the extra hits of Sweeping Strikes and Blade Flurry that follow a Chaos Strike
  each hang a Glaive too, so a whole pack builds up at once.
- Every second, each enemy's Glaives fire a Fel Bolt at it, stronger with more Glaives, and Eye Beam overcharges
  them. Each enemy keeps its own Glaives and its own timer.
- All 15 options were rewritten for the new loop. **Your Fel Barrage picks are cleared, so open `/runes` and choose
  again.**
- Needs the new client patch.

## 2026-12-20: Two runes that share a button now work together

- **Void Knight with Thousand Whispers:** Void Lash, in Mind Flay's place, now adds the Whispers of the three Mind
  Flay ticks it strikes as (two each with Deep Flay), the way it already raises an acolyte for Hollow Congregation.
- **Red Communion with Plaguefield:** the Blood Boil that Crimson Communion casts now erupts the Plaguefield, as a
  pressed Blood Boil does.

## 2026-12-20: Every ability keeps its own cooldown

- **Abilities no longer lock other classes' abilities.** The game grouped some cooldowns across classes because no
  class knew another's spells. For a Hero that meant Fire Blast, Icy Touch, Mind Blast and Exorcism put the three
  shocks on cooldown, Mortal Strike locked Mangle and Bloodthirst, Shield Slam locked Shield of Righteousness, Aimed
  Shot locked Chain Lightning and Multi-Shot, and Lay on Hands locked Power Word: Shield for 20 minutes. Now 93
  abilities each have a cooldown of their own, unchanged in length.
- The three **shocks** each have their own cooldown, as do the three **Judgements** and **Recklessness, Retaliation
  and Shield Wall**.
- Utility still shares: stances, aspects and presences, interrupts, taunts, stuns and other crowd control, stealth,
  sprints, disarms and tracking. You still can't chain five interrupts or stuns.
- Needs the new client patch.

## 2026-12-19: Runes keep to their own kits

Every Legendary Rune's options now play on what the rune itself does: its own abilities, its own resource and its
own payoff. Options that leaned on another class's spells (a Flame Shock on a cat rune, an Icy Touch on a pistol
rune) are gone or rebuilt. **Every option that changed has its pick cleared, so open `/runes` and choose again.**
Options that kept their effect keep your pick.

- **Sanctified Paragon** plays on its own aura. Its Judgment, Crusader Strike, Holy Shock and Shield of Righteousness
  lines are replaced: the turn-on burst fires at most once every 15 sec, and an enemy in the aura 3 sec in a row
  takes 10% more from it. New: Rekindled Presence, Tithe of the Throng, Radiant Pulse, Paragon's Mercy, Bastion of
  Faith, Dawnward and Paragon's Aegis (once every 15 sec).
- **Stormbound Conduit:** Maelstrom Conduit builds charges from your critical strikes, not Maelstrom stacks.
- **Echoing Thunder:** options on its own Thunder and Thunderfield: Rumbling Heart, Eye of the Storm,
  Grounding Echo, Heavy Peal, Resounding Ward.
- **Wellspring:** Bursting Spring, Undying Tide, Brimming Current, Ebb and Flow, Spillway Shield.
- **Rising Tide** no longer boosts Earth Shield; a surge at 75% Tide or more gives mana. New: Wave Anchor, Swift
  Tide, Living Tide, Lingering Swell, Spring Tide.
- **Wandering Mist** spreads Enveloping Mist (15%) instead of Renew. New: Clinging Mist, Rippling Mist, Surging
  Thread, Deepening Channel, Enveloped Breath.
- **Crane's Teachings:** 4 Teachings make your gusts 30% stronger (no Thunder Focus Tea needed). Spinning Crane Kick
  becomes **Crane Spin**, healing injured allies within 8 yards for 40% of your spell power, and gives a Teaching
  when it hits 3 or more enemies. Chi-Ji is out. New: Patient Lessons, Sharp Lesson, Risen Gust, Crane Wings, Rising
  Echo, Cocooning Rise, Turning Wheel.
- **Dawnbound Crusader:** Aegis, Sunfire, Reaffirmation, Lasting Dawn, Searing Vow.
- **Hollow Congregation:** Dissonance works on any enemy with your damage over time.
- **Shattered Sun:** Blazing Dawn (the first Fireball of each Dawn is instant) and Howling Dusk (the first Ice Lance
  of each Dusk splashes 8 yards).
- **Spectral Blade** runs on combo points, Eviscerate and the phantom only. New: Shadow Twin, Coup de Grace, Second
  Shadow, Cutthroat Tempo, Blood Price, Lingering Edge; Fatal Opening and Marked for Murder reworked.
- **Wild Hunt** runs on your pet, Kill Command and Multi-Shot. New: Pack Leader, Pack Tactics, Volley Hunt, Call of
  the Pack, Return to Master, Spirit Bond.
- **Arcane Mind** runs on Arcane Blast, Arcane Missiles and Mind Unbound. New: Arcane Ripple, Downward Spiral, Heavy
  Blast; Last Reserve and Mind Rush reworked.
- **Splintered Crown:** Blizzard is out; Frostbolt and Ice Lance build and spend Splinters. New: Shard Volley, Frozen
  Echo, Crystal Burst, Splitting Bolt, Swift Formation; Shatter roots for 2 sec on a Frostbolt critical strike.
- **Flame Speaker:** the Living Bomb core is gone. New: Searing Brand, Ashen Litany.
- **Astral Horizon:** Barrage's mana no longer depends on Mind Unbound.
- **Guiding Light** moves its star with Greater Heal only. New: Desperate Light, Lingering Light, Trail of Light,
  Steady Passage, Starburst Farewell, Greater Farewell.
- **Elune's Guardian:** Starfire on Moonlit Prey calls the owl back; Wrath, Moonfire and Hunter's Mark are out. New:
  Elder Sentinel, Watchful Owl, Gathering Flight, Talons of Night, Twin Moons, Hunted by Moonlight.
- **Astral Convergence** no longer needs Flame Shock, Lightning Bolt or Frostbolt. New: Starfall Shards, Dawn Chorus,
  Shared Light, Solar Scorch; its set is now The Wildfire.
- **Ursoc's Champion** no longer uses Earth Shock, Thunder Clap, Regrowth or Rejuvenation. New: Heavy Paws, Ursine
  Quake, Bark Mantle, Hibernating Heart, Rooted Stance.
- **Duelist** drops Icy Touch and other classes' shots; Broadside loads powder and readies Dead Aim. New: Ricochet,
  Coup de Grace, Fourth Blast, Riposte Draw.
- **Stormreaver** drops Flame Shock, Lightning Shield and Maelstrom Weapon: Magma Surge resets Lava Lash and
  Discharge builds from Stormstrike. Static Strikes, Magma Breaker, Hot Hand and Ride the Lightning reworked; new
  Molten Brand and Thunderhead.
- **Ember's Wrath** drops Flame Shock, Pyroblast and Icy Touch. New: Kindled Claws, Flashpoint, Smoldering Rake,
  Searing Rend, Cauterize; Ember Rush gives Energy back.
- **Whitefang** drops Frost Shock, Flame Shock, Frostbolt and Moonfire. New: Brittle Bones, Winter's Echo, Stalking
  Chill, Pack Prey, Rime Trail, Feast of Winter, Cold Pursuit; its set is now The Stalker.
- **Red Communion** drops Corruption, Thorns, Rend, Earth Shield, Death Coil and Holy Shock. New: Crimson Tithe,
  Blood Chain, Overflowing Veins, Pulse Ward, Bloodburst, Crimson Bulwark.
- **Primal Worldwarden** drops Blood Strike, Judgement, Consecration, Earth Shield and Death Coil. New: Rippling
  Commands, Echoing Totem, Heartstone Ward, Worldguard Surge, Totemic Surge, Emberline Ward.
- **Black Covenant:** the curse bonus is gone; Covenant Lash scars its target (6% less damage to you for 8 sec). New:
  Void Shell, Ablative Void, Deepening Drain, Hollow Hunger, Void Rebuke, Petitioner's Lash.
- **Hungering Rift** drops Immolate, Haunt, Shadow Word: Pain, Curse of Agony, Death Coil and Drain Soul; below 25%
  health the host lashes every 1.5 sec. New: Rending Maw, Starving Maw, Corrupt Anchor, Glutton's Echo.
- **Howling North:** a marked enemy's death freezes the ground. New: Frozen Ground, Rallying Gust, Deepening Cold.
- **Trueshot** leaves Exposed Target; an Aimed Shot at 5 Aim charges your next Trueshot with Arcane. New:
  Overflowing Aim, Marked Weakness, Arcane Arrow, Splintering Arrow.
- **Coiled Serpent:** an execute-range Chimera bite, Steady Shot at 10 Venom cuts Chimera's cooldown, and Serpent
  Sting builds faster after a bite. Eight new options.
- **Scarlet Benediction:** Holy Shock on an enemy places an Echo on an injured ally. New: Echoing Shock, Shielded
  Echo, Renewing Echo, Vow of the Wounded, Drifting Petals, Crimson Tide.
- **Evergrove:** Swiftmend sends a stack seeking. New: Tending Roots, Barkwoven, Far Seeking, Seed Drift, Swift
  Seeding, Blooming Ground, Verdant Surge.
- **Iron Reckoning:** blocks shorten Shield Block and grow the Shield Slam impact. New: Aftershock, Iron Brand,
  Retaliation, Shaking Ground, Stored Force, Echoing Slam, Rending Impact, Last Bastion, Wall of Iron.
- **Crimson Tempo:** Sweeping Rhythm without Sweeping Strikes. New: Rolling Thunder, Accelerando.
- **Festering Host:** 8 Ghouls frenzy on their own, and a 5-Ghoul feast makes Death Coil a 3-coil volley. New: Grave
  Feast, Plague Volley, Ghoul Brute.
- **Returning Glaive:** a critical Chaos Strike adds 2 Charges, and the glaive comes back in full when the anchored
  enemy dies; Eye Beam and Fel Rush are out. New: Dancing Anchor, Barbed Anchor, Ricochet Recall, Shattering
  Recall, Whetted Edge, Rebound Throw, Glaive Frenzy.
- **Condemned:** every other Rend tick carves a Wound; Cruel Strikes come from Mortal Strike and Slam critical
  strikes. New: Headsman's Due, Bloodsworn Oath, Wrathful Oath.
- **Final Verdict:** Hammer's Fervor, Storm Verdict and Hammer's Sentence replace the seal, Consecration and Avenging
  Wrath options; Crusader Strike critical strikes give Zeal.
- **Rising Dragon:** Dragon's Spirit and Jade Serpent replace the Storm, Earth, and Fire link.
- **Sworn Aegis:** the Burden runs on your own blocks, Avenger's Shield and Holy Shield. New: Many Hands, Returning
  Burden, Renewed Aegis, Oathbound, Vow of Shelter, Humbling Aegis.
- **Ashen Pyre:** Fanned Flames and Roaring Pyre replace the Searing Pain and Doom options.
- **Silver Aegis:** Penance bolts lay Wards; Power Word: Shield on an ally in danger fills your Vigils once a minute.
  New: Layered Ward, Shared Ward, Passing Ward, Penitent, Last Vigil, Heart of the Nova, Wide Nova.
- **Soul Reliquary:** Death Harvest, Rekindled Souls and Thorned Harvest; Full Reliquary and Soul Shroud replace the
  Metamorphosis and Blur options.
- **Infernal Bastion:** branded enemies' blows and Immolation Aura stoke Embers. New: Fanned Embers, Smoldering
  Coals, Spreading Brand, Aura Brand, Brand Wall, Blazing Bastion.
- **Thousand Whispers:** Echoing Pain and Deep Flay replace the Vampiric Touch and Devouring Plague options.
- **Seraphic Form:** Radiance comes from the rune's own critical heals. New: Guardian's Grace, Blessed Echo,
  Sheltering Wings, Lingering Flare, Radiant Cascade.
- **Spirit Triad:** Storm, Earth, and Fire no longer calls spirits. New: Spirit Tether, Earthen Fists, Dragon's
  Summons, Crane's Call, Resounding Echo, Triad Renewal.
- **Magma Heart:** Elemental Mastery is replaced by an opener: 3 sec out of combat fills the Heart to 10. New: Chain
  Reaction, Kindled Heart.
- **Infernal Legion:** Chaos Bolt and Metamorphosis no longer call imps. New: Brood Call, Culling Brood, Seared Mark,
  Fel Frenzy.
- **Penitent Flame:** Mind Blast and Shadow Word: Pain no longer give Fervor. New: Penitent's Litany, Consuming
  Flame.
- **Soul Harvest:** Haunt no longer harvests. New: Twin Afflictions, Soul Siphon, Wailing Harvest, Soul Flood,
  Corrupting Reap, Soul Trance.
- **Fel Barrage:** Fel Barrage no longer overcharges glaives. New: Glaive Storm, Splitting Glaive, Gaze Glaives,
  Overcharged Afterglow.
- **Spellblade:** your Bound Spell deals 25% more to an enemy you struck in melee in the last 5 sec (was: other
  spells). Blinkstep becomes Bound Rush.
- **Venomweaver:** Garrote no longer adds Toxin, and poisons no longer stack with Shaman weapon imbues; the burst
  bonus needs 5 doses of Deadly Poison. New: Concentrated Dose, Venom Cycle.
- **Nightmantle:** Shadow Ambush is free only in Stealth or Vanish, and your clones repeat it; Shadowstep is out.
  New: Gathering Shades, Shade Surge, Shadow Chorus, Executioner's Shade.
- **Tempest of Steel:** Whirlwind pulls your cyclones to you and they cut at once; Thunder Clap and Bladestorm no
  longer drive the rune. New: Converging Gale, Storm Lash, Shredding Steel, Tailwind, Steel Squall.
- **Exorcist:** Consecration burns while you hold 3 Sanctity; Holy Shock and Holy Wrath no longer build it. New:
  Crowded Hallow, Sacred Soil.
- **Deathcaller:** Death and Decay leaves the rune. New: Death's Chorus, Rotting Ricochet, Howling Legion.
- **Thornstorm:** Overgrowth and Rebounding Briars replace Briar Ward and the Typhoon option.
- **Wildfire Trapper:** Arcane Shot, Serpent Sting and Wing Clip no longer feed the satchel. New: Deep Satchel, Live
  Fuse, Tripwire, Kindling.
- **Raptor Pack:** Wing Clip, Counterattack, Explosive Trap and Disengage no longer feed the pack. New: Torn Flesh,
  Blood Scent, Pack Pounce, Marked Prey, Circling Pack, Bloodlust.
- **Fel Tempest:** storms come only from Blade Dance and Eye Beam. New: Twin Dance, Storm Chaser, Eye of Chaos,
  Dancing Winds, Fel Surge.
- **Plaguefield:** Pestilence, Death Coil, Scourge Strike and Horn of Winter no longer erupt the field. New: Chain
  Eruption, Lingering Rot, Plague Burst, Shifting Grave.
- Needs the new client patch.

## 2026-12-18: Moonkin Form and Furor toned down, Shadowform buffed

- **Moonkin Form** now raises the armor of your cloth and leather only (370%, unchanged). Mail and plate keep their
  normal armor in the form, as in Bear and Dire Bear Form.
- **Furor** gives 1% Intellect per rank in Moonkin Form, 5% at 5/5 (was 2% per rank, 10%).
- **Shadowform** increases your Shadow damage by 20% (was 15%).
- **Improved Shadowform** now also increases the damage of all your spells by 4% per rank (8% at 2/2) while you are
  in Shadowform, and works only in Shadowform. The Wildcard offers it only to Heroes who know Shadowform.
- **Fixed:** in Stormwind, people, NPCs, trees and props no longer blink in and out (client patch).

## 2026-12-17: Howling North reworked, Festering Host feasts pay more

- **Howling North no longer starves you of runes.** Howling Blast now gives back the Unholy rune it spent, and
  gives a stack of Gale Force for each enemy it hits (up to 3).
- **Frost Strike is the builder:** on a marked enemy it gives 2 stacks of Gale Force, and its extra Frost hit is
  20% of your attack power (was 12%). Icy Touch still gives 2.
- **Obliterate is the sentence:** on a marked enemy it spends all your Gale Force on the Howling Storm, 40% of your
  attack power to every marked enemy for each stack (200% at 5). You no longer have to sit at exactly 5 stacks.
- **The third slot, now called Sentence, changes how the storm pays out:**
  - **Shattering Sentence** (new): every enemy the storm hits shatters into the enemies around it.
  - **Relentless North** (new): the storm resets Howling Blast, and the next one is free.
  - **Winter's Herald** (new): after the storm, your next Howling Blast, Icy Touch or Frost Strike deals double
    damage and fills Gale Force to 5.
  - Icy Wound stays, and Cold Recovery now keeps 2 stacks.
  - Northern Endurance, Winter's Mending and Glacial Flow are gone. Your third-slot pick is cleared, so choose again.
- **Winter's Reach** now makes Frost Strike give 3 stacks. **Winter's Return** raises Frost Strike's hit to 40%.
- **Festering Host:** Ghouls hit 25% softer (12% of attack power a swing, was 16%). Eating them with Death Coil now
  pays much more: each Ghoul consumed adds 60% of your attack power as Shadow damage (90% with Frenzied Feast), on
  top of the 25% more damage per Ghoul.

## 2026-12-17: Targeted rerolls back to 1 Eye a try

- **A targeted reroll costs 1 Eye of Unlearning a try again**, the same as a plain reroll. The guarantee is
  unchanged: what you hunt is sure to come within 300 tries, and tries you already spent still count. The price
  will go back up closer to release.

## 2026-12-17: The Northshire training yard, hand-built

- **Northshire's training yard is rebuilt by hand:** a fenced arena on the abbey lawn with archery targets, hay, a
  supply wagon and worn dirt paths. Needs the next client patch.
- **Six training dummies:** Training Dummy, Cleave Training Dummy, Healing Training Dummy, Cleave Healing Training
  Dummy, and two new **Heroic** dummies, half again as large: the Heroic Training Dummy fights like a raid boss
  (three levels above you), and the Heroic Healing Training Dummy has a much bigger health pool and bleeds harder.
- The two old dummies beside Silas Darkmoon and the Keeper of the Ember are gone; the yard's dummies replace them.

## 2026-12-17: No more melee Moonkins

- **Moonkin Form can't use melee abilities any more:** Mortal Strike, Sinister Strike, Crusader Strike, Chaos
  Strike, the runes' strikes and every other melee attack say "You can't do that while shapeshifted". Spells,
  ranged attacks and your auto attack still work. Leave the form to use them.

## 2026-12-17: Wider Fists of Fury, smaller Raptors

- **Fists of Fury hits a much wider area:** a 120 degree cone in front of you, 10 yards deep (was a narrow 60
  degree cone, 8 yards). Needs the next client patch.
- **Raptor Pack's Raptors are back to a normal raptor's size.** They were drawn twice as large as intended; the
  Matriarch is still the biggest of the pack.

## 2026-12-16: Fel Storm and Steel Cyclone toned down

- **Fel Tempest's Fel Storms deal 25% less damage:** each strike is now 9.75% of attack power (was 13%). They were
  out-damaging everything else a Demon Hunter does.
- **Tempest of Steel's Steel Cyclones deal 25% less damage:** each cut is now 45% of attack power (was 60%). They were
  tuned alongside the Fel Storms and ran just as hot.

## 2026-12-16: The Northshire drill yard

- **Northshire Abbey's lawn, south of Silas Darkmoon and the Keeper of the Ember, is levelled into a drill yard**
  for the training grounds: single-target and cleave dummies at the far end, healing dummies by the NPCs, all on
  flat ground. One tree made way for it. Needs the next client patch.

## 2026-12-16: New Legendary Rune: the Radiant Blade

- **Rune of the Radiant Blade** (Melee, Paladin): every melee ability builds Divine Guidance, Crusader Strike and
  Judgements most. Divine Storm spends it all on a Radiant Echo, a second wave of light that hits every enemy around
  you for its full damage plus 15% for each Guidance. Crusader Strike with 5 or more calls a burning sword down from
  the sky onto your target, and Judgements Sear what they hit.
- **Holy Shock becomes Light Sear:** a column of light slams one lone enemy for heavy damage, or a Sunburst blasts
  the whole pack around it. A Seared enemy takes both.
- It has 15 options, three suggested builds and a tracker bar, and brand-new spell effects in white-gold and fire.

## 2026-12-16: Titan's Grip takes polearms

- **Titan's Grip now lets you wield polearms,** in either hand, alongside another two-handed axe, mace, sword or
  polearm. Staves and fishing poles still can't be paired.

## 2026-12-16: Rune effects no longer apply your poisons

- **Runes' own hits no longer apply your weapon poisons or weapon enchants.** Fel Tempest's storms, rune echoes,
  extra strikes and the like had been applying them with every hit. Your own attacks and abilities (a rune's
  replacement ability included) still do, and Venom Burst still applies them as it says.

## 2026-12-16: Abilities only light up when they work

- **Hammer of Wrath, Execute and Kill Shot only light up when the target is below 20% health,** Deep Freeze only on a
  frozen target and Revenge only after you block, dodge or parry, as they used to. They had been lit all the time,
  even though casting them did nothing. If a rune of yours lifts the rule (Avenging Hammer, the Headsman, the
  Glacier, the Avenger, and the legendary runes that free Execute or Kill Shot), the button stays lit for you. Needs
  the next client patch.

## 2026-12-16: Training grounds in Northshire

- **A training ground for every role.** Four stations, spread out so nobody cleaves anyone else's dummies: a
  single-target Training Dummy, a cleave pack of four, and for healers a Healing Dummy and a group of four. Healing
  Dummies keep losing health for you to mend (the single one takes a heavy hit every 12 sec) and size themselves to
  you, so your heals feel the same at any level.
- **It looks the part.** Each station glows with its own runic circle (gold for single target, red for the cleave
  pack, green for healing), flanked by braziers, banners, weapon racks, an archery target and first aid supplies,
  with a griffon banner in the middle and lampposts lighting the yard at night.

## 2026-12-16: Fel Barrage's Chaos Gaze works

- **Fel Barrage's Chaos Gaze option now cuts Eye Beam's cooldown to 20 sec, as it says.** The server cut the
  cooldown, but your action bar kept the full 30 sec and wouldn't let you cast it sooner. The cut is now part of the
  option itself, so the button is ready at 20 sec. Needs the new client patch.

## 2026-12-16: Onyxia's bait pads stand out

- **Onyxia's Deep Breath bait pads are easy to spot.** A lit clutch's pad now shows a swirling violet and cyan vortex
  with a glowing rim and a pink beam of light standing on it: the spot to bring the breath to. Needs the new client
  patch.

## 2026-12-16: Targeted rerolls cost 5 Eyes a try

- **A targeted reroll now costs 5 Eyes of Unlearning a try** (plain rerolls still cost 1). It carries bad-luck
  protection, so it is priced above a plain reroll. Its guarantee is unchanged: the ability or talent you hunt is
  sure to come within 300 tries, and tries you already spent hunting it still count.

## 2026-12-16: Release at the dungeon entrance, no more dungeon keys

- **Releasing your spirit in a dungeon brings you back to life at its entrance**, inside, at full health and mana:
  no ghost run from the graveyard outside. Raids and the Firepit are unchanged.
- **Dungeon doors no longer need keys.** Scholomance's Skeleton Key, Stratholme's Key to the City, Blackrock Depths'
  Shadowforge Key, Dire Maul's Crescent Key, the Scarlet Key, Gnomeregan's Workshop Key, and the Shadow Labyrinth,
  Arcatraz and Shattered Halls keys. Most of these doors now start open. The few whose opening starts an event
  (Uldaman's Keystone, the Shadowforge Lock, Stratholme's Gauntlet and Service Entrance gates, the Gordok doors in
  Dire Maul, the Scarlet Chapel Door) open with a click. If one of those still asks for a key, delete your WoW
  folder's **Cache** folder.

## 2026-12-16: Dungeon BoEs return, Equip bonuses scale

- **Dungeon BoEs are back.** The greens, blues and purples that bind when equipped drop in dungeons again as
  themselves, scaled to the party's level and tagged **Dungeon Scaled**: greens every 5 levels, blues and purples at
  every level. Purples are the best gear you can find while leveling. At 60 they are item level 110, a step above
  normal dungeon gear (95) and below heroic boss gear (120); blues are 95, greens 85.
  Classic greens' "of the Bear"-style stats now scale with them too.
- **Dungeon gear's green "Equip:" bonuses now scale.** Spell power, attack power, mana per 5 sec, ratings, block value
  and the like follow the item's level like its other stats. Before, a dungeon piece scaled down to a low level kept
  its full bonuses and beat everything else around it. Chance-on-hit effects are unchanged.

## 2026-12-15: Bosses hit tanks normally again

- **Dungeon bosses no longer deal extra damage to tanks.** They dealt 2.25 times their damage to Tank Heroes and 85%
  to everyone else; now everyone takes the same damage from bosses and what they summon.

## 2026-12-15: Spellstrike nerf

- **Spellblade: Spellstrike deals a third of its old damage.** Each melee hit's Spellstrike now deals 14% of your
  blade power, down from 42%. Spellsteel, Spellsurge and the Bound Spell's payoff are unchanged, so casting the
  Bound Spell is now a much bigger part of the Spellblade's damage.

## 2026-12-15: Heroic Dungeon gear upgrades

- **Heroic gear can be upgraded.** Every piece a heroic dungeon boss drops is now **Heroic Dungeon 0/8** (its
  tooltip shows it under the item level). Each upgrade adds 2 item levels, and its stats, armor and weapon damage
  grow to match, up to 8/8 (item level 136).
- **Emblems of Heroism** pay for upgrades. Every heroic dungeon boss gives each player 1, and the last boss gives 3.
- **Upgrade costs:** 5 Emblems for 0 to 1, then 3 more for each rank after (8, 11, 14 and so on, up to 26). Going
  from 0 to 8 costs 124 in total.
- **Upgrade Forgemasters** stand in every capital, Shattrath and Dalaran. Talk to one to open the new **Item Upgrade**
  window:
  - Click the item icon to pick any Heroic piece you're wearing or carrying.
  - Use **Upgrade To:** to choose the rank you want, even several at once if you have the Emblems.
  - Compare the item's stats now and after the upgrade, then press **Upgrade**.
  - The item keeps its enchants, gems and random stats.
- **Update your client patch** to see upgraded items properly.

## 2026-12-15: Any mount anywhere

- **Flying mounts work everywhere.** Summon any mount, flying or not, anywhere you could use a ground mount. In
  Azeroth (and anywhere flying isn't allowed) a flying mount runs on the ground at its ground speed; it takes to the
  air only in Outland and Northrend (Northrend still needs Cold Weather Flying). **Update your client patch.**
- **Parry is back.** Every Hero knows Parry again (it went missing from the spellbook).

## 2026-12-14: `.gear` replaces `.firepit gear`

- **New `.gear` command** for a full Fireforged kit at item level 120, replacing `.firepit gear` and
  `.firepit tierset`: `.gear <melee|ranged|caster|healer|tank> [1h|2h|mh]`.
  - **1h** gives two one-handed weapons, **2h** two two-handers (for Titan's Grip), **mh** a main hand and an off
    hand (a shield, or a tome for casters and healers). Leave it out for the role's usual: tank and healer get main
    hand and off hand, the others two-handers.
  - Casters and healers with **2h** get two staves or two two-handed maces; add `staff` or `mace` to pick.
  - **Ranged** also gets a longbow; **caster** and **healer** a wand.
  - No Titanforged pieces, effects or tier sets: those come from the Firepit.
  - The old stat mix names (tiger, monkey, hunt, eagle, owl, elder, sorcerer, bear, champion) still work.

## 2026-12-14: Crane's Teachings and Coiled Serpent tuning

- **Crane's Teachings:** two options that did almost nothing now pull their weight.
  - **Diligent Student:** each Tiger Palm gives 2 Teachings instead of 1 (still up to 6).
  - **Quickened Lesson:** Rising Sun Kick also gives you 2 Teachings. It no longer makes Vivify instant and free,
    which rarely came up with Blackout Kick ready every 4 sec.
- **Coiled Serpent:** stronger overall, with the options closer together.
  - Chimera Shot's bite deals 45% of your ranged attack power plus 15% a Venom (was 25% plus 12%).
  - Deep Coil holds 12 Venom (was 15). It was far ahead of every other Venom option.
  - Lingering Venom leaves 7 (was 4).
  - Twin Fangs' critical ticks add 3 Venom (was 2).
  - Scorpid Venom builds three times as fast (was twice).
  - Viper Coil adds 8 (was 3).
  - Gaping Fang bites for 19% a Venom.
  - Spitting Cobra hits the others for 24% of the bite (the bite itself is bigger).
  - Aimed Fang readies Aimed Shot at 7 or more Venom (was 10), and with it Aimed Shot adds 5 Venom (was 2).

## 2026-12-14: Five new Legendary Runes

- **Rune of the Crane's Teachings** (Healer, Monk): heal with your fists. Each Tiger Palm gives a Teaching; Blackout
  Kick spends them, kicking once more for each, and every kick sends a Gust of Mist to your most injured ally. Rising
  Sun Kick heals everyone carrying your Renewing or Enveloping Mist and makes those mists last longer.
- **Rune of the Rising Tide** (Healer, Shaman): Healing Stream Totem becomes the Tidewell Totem. Heals you cast on
  allies near it fill it with Tide (Healing Wave fills it fastest), and when its time is up the tide comes back as
  one great surge on the most injured allies around it, the lowest healed most.
- **Rune of the Infernal Bastion** (Tank, Demon Hunter): while Immolation Aura burns, every blow that lands on you
  (or that you dodge or parry) stokes an Ember, each cutting the damage you take. Fiery Brand spends them, branding
  the pack: branded enemies hit you softer and burn, and a brand leaps on when its enemy dies.
- **Rune of the Coiled Serpent** (Ranged, Hunter): Steady Shot lays your Serpent Sting for you, and the sting builds
  Venom on its enemy with every tick and shot. Chimera Shot bites with it all at once, and Kill Shot finishes what
  the serpent started. Needs no pet and no Trueshot, and can be bound beside it.
- **Rune of the Raptor Pack** (Melee, Hunter): Raptor Strike rakes everything in front of you and leaves it bleeding.
  Mongoose Bite calls a pack of raptors that leap from one bleeding enemy to the next. Bound with the Wildfire
  Trapper, Mongoose Bite throws your bombs only while you hold fewer than 2 Ferocity.
- Each has 15 options, three suggested builds and a tracker bar.

## 2026-12-14: Fairer Fireforged stats

- **Hit Chance on Firepit gear is a small boost now:** +1% on a piece (+2% on a head, chest or legs near item level
  180) instead of up to 6%, so one or two pieces no longer reach the hit cap. Pieces too small to carry a whole +1%
  roll other stats instead, and a Titanforged roll never boosts Hit Chance.
- **No more doubled stats:** a piece's green Equip: bonuses never repeat a stat it already has. A piece with spell
  power among its white stats won't add more spell power on top, and the same goes for attack power. A bonus effect
  that gives spell or attack power also keeps its minor effect from giving the same.
- **Firepit Tier II gear** no longer carries 25% more stats than a Tier I piece of the same item level: your gear's
  item level alone decides its stats. Fireforged gear now sits a little under Onyxia's raid gear of the same item
  level, and Tier II's higher item levels are its upgrade. Pieces you own update too (their Hit Chance and Tier II
  stats; a doubled bonus on an existing piece stays).

## 2026-12-14: Onyxia's Lair hits for real, Trueshot loads faster

- **Onyxia's mechanics deal set damage** instead of a share of your health, so your gear matters: a well-geared
  Hero shrugs off what kills an undergeared one. They're sized for a damage dealer's **10,000-15,000 health** at
  item level 150, and the deadly ones stay deadly. On Normal (Heroic 20% more):
  - **Cleave:** 6,000 to her tank, 9,000 to anyone else in front of her.
  - **Flame Breath:** 9,000 to her tank, **20,000** to anyone else.
  - **Tail Sweep** and **Wing Gust** 7,000, **Wing Buffet** 3,500.
  - **Fireball:** 5,500 to its target and 4,000 to everyone within 8 yards.
  - **Blast Nova:** 8,000. **Fissures:** 11,000. **Erupting lanes:** 14,000. **Scorched lanes:** 1,000 a second.
  - **Deep Breath:** **40,000**. Don't stand in the lane.
- **Onyxia's** swing is about **70% stronger** (5,500 on Normal, 7,400 on Heroic).
- Her **whelps** have **five times** the health and her **Lair Guards** over **three times**; both hit for set amounts
  (a whelp about 1,300, a guard about 3,000) instead of a dungeon whelp's few hundred.
- **Fixes:** her abilities now respect immunities (Divine Shield, Ice Block and the like), a Fireball hits its
  target and splash **once** instead of once per Hero nearby, the stock eggs no longer hatch stray whelps when
  walked past, Bellowing Roar no longer sets off the old lava fissures, and a Lair Guard no longer stalls on its
  way to a clutch.
- **Trueshot** loads arrows faster: **Arcane Shot loads 3 arrows** and a **critical Steady Shot loads 2** (both at
  no Aim boost), on top of their Aim. Aimed Shot still loads one empowered arrow. When your quiver is full, a
  stronger arrow now replaces your weakest instead of being lost.
- **Snap Shot** (Trueshot option) now makes the arrows Arcane Shot and Steady Shot load as strong as your Aim would
  make an Aimed Shot, without spending it. Update your client with the launcher for the new texts.

## 2026-12-13: Fireforged effects toned down, Onyxia's gear up

- The green **Equip** and chance-on-hit effects on Fireforged and Emberforge Cache gear are **a sixth** as strong:
  an item level 180 piece now gives about **+50 spell power** or **+75 attack power** (it was +300 and +450), and
  the ratings, mana and proc buffs come down the same way. The small effect every piece carries comes down with
  them. Gear you already have changes too. Thundering Strike's damage and the percentage effects are unchanged.
- **Onyxia's** gear carries **30% more stats**, so a Heroic piece sits just under an item level 180 Fireforged one.

## 2026-12-13: Onyxia's gear item level

- **Onyxia's** gear is now **item level 150** on Normal and **162** on Heroic, with stats to match (it was showing
  around item level 70, below heroic dungeon gear). The Dungeon Journal shows the new item levels, and pieces you
  already have rise with it.

## 2026-12-13: Trueshot reworked

- **Trueshot** is now the single-target hunter rune. **Steady Shot** and **Arcane Shot** build **Aim** (up to 5),
  and each Steady Shot takes 1 sec off Aimed Shot's cooldown. **Aimed Shot** spends all your Aim, 15% stronger for
  each, and **loads an arrow** of that strength (up to 5).
- **Trueshot** now takes **Rapid Fire's** place: instant, 20 sec cooldown, it looses every loaded arrow at your
  target in a quick volley. Aimed Shot is Aimed Shot again.
- Hunter's Mark's Exposed Target and Silencing Shot's Arcane blast stay; the pierce and Multi-Shot's charge are gone.
- **15 new options**: Steady Hand, Focused Aim, Snap Shot, Rapid Reload, Arcane Infusion; Perfect Shot, Marked
  Weakness, Arcane Arrow, Venom Arrow, Full Quiver; Deadeye, Executioner, Follow-Up Shot, Steady Recovery, Quick
  Recovery. Your Trueshot picks were cleared, so choose again.

## 2026-12-13: Wild Hunt and Trueshot buffed again

- **Wild Hunt** and **Trueshot** deal another **50% more damage** on top of today's earlier buff (about 2.4 times
  what they dealt this morning).

## 2026-12-13: Onyxia's Lair in the Dungeon Journal

- The Dungeon Journal now lists **Onyxia's Lair** with the Classic raids, at level 60 for 10 to 40 players, with its
  Normal and Heroic difficulties (it was hidden away under Wrath of the Lich King at level 80).

## 2026-12-13: Wild Hunt and Trueshot buffed

- **Wild Hunt** and **Trueshot** deal about **60% more damage** (everything the rune adds and the abilities it
  powers).

## 2026-12-13: Fewer sockets on Fireforged gear

- Fireforged gear rolls sockets far less often: about 4 in 5 pieces now have none, 1 in 6 has one and 1 in 25 has
  two (it was over a third with sockets). Titanforged pieces can still roll a third. Pieces you already have keep
  their sockets.

## 2026-12-13: Caster weapons, Blink

- Casters no longer get only staves from the Firepit. A caster's weapon spoil is now any caster weapon for the hand:
  after a two-hander a staff or a two-handed mace; after a one-hander a new main-hand Pyre Scepter or Pyre
  Spellblade, a mace or a dagger. The off hand gets a tome, or a mace or dagger if you can dual wield. They all carry
  caster stats.
- Blink no longer shares a cooldown with Sprint and Dash: using either greyed Blink out for minutes. It keeps its own
  15 second cooldown. Update your client with the launcher.
- The launcher (0.3.23) no longer turns Maximized back on in the game's Video options every time it starts.

## 2026-12-13: Flying in Dalaran

- You can now summon a flying mount in Dalaran and fly over the city. Northrend still needs Cold Weather Flying.
  Update your client with the launcher.

## 2026-12-13: Fireforged gear back to level 10

- Fireforged gear (the Firepit's spoils, every tier) is back to requiring level 10, as before. The level 60
  requirement is reverted for now.

## 2026-12-13: Onyxia's Lair

Emberforge's first raid: **Onyxia's Lair**, a flex raid for 10 to 40 Heroes at level 60. For now a Game Master
opens it for your group.

- **Two difficulties, two lockouts.** Normal and Heroic both take 10 to 40 Heroes, and each has its own weekly
  lockout. Onyxia grows with the raid you bring.
- **Her own loot.** Onyxia drops her own loot table, scaled to level 60, and your group rolls for it.
- **The clutches.** Her eggs lie in six clutches around the lair. On Heroic, Tail Sweep knocks you into them and Lair
  Guards walk over to Stoke the Clutch: interrupt them or pull them away, or the clutch warms and hatches whelps
  when she takes off and lands.
- **Deep Breath, baited.** In the air a clutch lights up and a Hero is marked: stand on its pad and her breath burns
  that clutch for good. On Heroic two light up and you choose, and the lane you burn stays scorched.
- **Landing.** Bellowing Roar fears the raid, then fissures erupt. On Heroic, the scorched lanes erupt in the order
  you burned them, and at 15% she takes off one last time for the Last Clutch.

## 2026-12-13: Hollow Congregation and Thousand Whispers reworked

Both Shadow Priest runes are rebuilt from the ground up, with 15 new options each. Their picks are cleared: choose
again.

- **Hollow Congregation: The Congregation Grows.** Mind Flay raises a **Hollow Acolyte** for 20 sec, up to 6 at
  once. Each follows you and casts Hollow Bolt at your target every 1.5 sec, 10% stronger for each of your damage over
  time effects on it. **Mind Blast** leads their **Sermon**: every acolyte casts Mind Blast too and its time starts
  over. **Shadow Word: Death** performs **Last Rites**: every acolyte is sacrificed and detonates on the target,
  splashing the enemies around it. Options include Swelling Choir (8 acolytes), Zealots, Twin Shadows, Unison,
  Accusation, Litany, Last Word, Rising Again, Unholy Detonation and Void Communion.
- **Thousand Whispers: Contagion of Madness.** Shadow Word: Pain, Mind Flay and Mind Sear ticks add Whispers, now up
  to **10**, and each makes the enemy take **3% more** of your Shadow damage. At 10 its mind **Breaks**: Psychic
  Shatter hits it hard and **Whispers leap** to every enemy nearby, which can set off chains of Breaks through a pack.
  **Mind Blast** strikes with the Whispers on everything near its target and adds 3 more to each. **Shadow Word:
  Death** speaks the **Final Whisper**, spending every Whisper on its target in one blow. Options include Restless
  Whispers (15), Insidious Whispers, Crashing Tide, Wide Tide, Contagion, Shadowy Apparitions, Deathly Silence and
  Echoing Madness.

## 2026-12-13: Fel Tempest and Tempest of Steel buffs

- **Fel Tempest:** a storm now grows with every strike it lands, not only with each different enemy it hits
  (20% more each, up to 100%; whichever count is higher). On a single target the storms used to stay at +20%; now
  they ramp to full strength. Gathering Storm triggers once a storm is at full strength, either way.
- **Tempest of Steel:** Steel Cyclones cut for 60% of your attack power (was 34%).
- **Fel Tempest** also hits harder across the board: an old balance setting held the rune's own damage at 28%. It
  is now 55%, and Blade Dance is no longer reduced by 30% while the rune is bound.

## 2026-12-13: Enchanting Firepit gear

- Fireforged gear (the Firepit's spoils, every tier) requires level 60.
- Crit and haste rating on gear (the green lines: Swift Hands, Swift Casting, Quickened Prayer, Keen Blades,
  Far-Sight, Healing Focus) adds up across pieces again. Several pieces with the same line counted once, and taking
  one off could drop the stat entirely.
- Enchantments judge an item by its item level (or its required level, whichever is higher), not only its required
  level. Fireforged, Dungeon Scaled and Leveling Scaled gear is required level 10 at any item level, so Wrath's
  enchanting scrolls (they need a level 60 item) refused a level 60's Firepit gear. Now any piece of item level 60 or
  more takes them.
- The Gem Lord stands on Cartier & Co.'s floor (he was spawned just under it and fell through).
- **Lord Marrowgar is easier to read.** Coldflame on the floor is toned down: fewer fire models, and no swirling or
  runic overlays on the burning ground and its warnings. The pads for Marked for the Storm are now **gold**, with a
  fill that grows as the charge locks and a gold halo around each, so they no longer blend into the blue Coldflame. A
  raid warning names who has to stand on them.
- The world database import no longer fails on the heroic dungeons' SQL (Death Speaker Jargba's encounter order).
- **Wings of the Frozen Monstrosity:** a new cosmetic, frozen tendrils of bone reaching from your back. Every Hero in
  the run earns it by defeating Lord Marrowgar in the Firepit. Find it in the General tab of your spellbook.

## 2026-12-13: Shattered Sun: the Dawn options toned down

- **Midsummer:** your Fire spells deal 35% more at Dawn (was 50%) instead of 25%.
- **Kindling Dawn:** each Fireball at Dawn makes the next one deal 6% more, up to 30% (was 10%, up to 50%).
- **Wildfire Dawn:** Dawn sears for 18% of the hit, to every enemy within 10 yards (was 22% within 12 yards).
- **Ignite** no longer takes Dawn's bonus a second time: it is already a share of Fire hits that took it.

## 2026-12-13: Leveling gear stats, Restless Legion, Tauren weapons and helms

- **Leveling Scaled gear has its stats again.** Pieces from a Smoldering Adventurer's Cache at the lowest levels
  (item level 7-10) could come with "+0 Agility / +0 Stamina" lines: a green's stat budget is too small there, and
  the game rolled such a suffix on them anyway. Every new piece now gets one of its stat mixes that shows real
  numbers, or none (armor and damage only). Pieces already in your bags are unchanged.
- **Restless Legion** (Festering Host) now makes Army of the Dead's cooldown 4 minutes, and Night of the Dead takes
  half its usual cut off that: 2 minutes with both ranks. The talent used to overwrite the option (a 6 minute
  cooldown). The Army's tooltip still shows the talent's cooldown; the real one is on the button.
- **Tauren:** sheathed weapons no longer sink into the body. Daggers and swords hang outside the hips instead of
  going through them, and two-handers and shields sit on the back instead of in it (Tauren men and women).
- **Tauren hair under a helm:** the mane now hides under helms that hide hair, as every other race's does. The tuft
  of the tail still shows.

## 2026-12-12: A totem bar for Heroes

- **Call of the Elements, the Ancestors and the Spirits now have a totem bar.** The game only ever showed its totem
  bar to Shamans, so a Hero could cast a Call but never choose what it drops. Heroes who know a Call now get a bar of
  their own: the Call, its four totems (Earth, Fire, Water, Air) and Totemic Recall. Left-click a totem to drop it;
  right-click it (out of combat) to choose which totem that slot uses. A slot left empty drops your best totem of
  that element. The arrows switch between your Calls, each with its own four totems. Shift-drag the bar to move it.

## 2026-12-12: The Gem Lord, Orous, in Dalaran

- **The Gem Lord, Orous:** a new vendor in Dalaran's jewelers' shop (Cartier & Co.) who sells every Wrath gem and
  enchantment: all the uncommon, rare and epic gems, the meta diamonds, the enchanting scrolls, the head arcanums,
  shoulder inscriptions, leg armors, armor kits, spellthreads, the Eternal Belt Buckle, the Titanium chain, spike
  and plating, and the scopes. Talk to him and pick a list. Gems cost 1g, 4g or 12g (metas 10g), scrolls 3-15g and
  the rest 2-20g.
- **Wrath enhancements at level 60:** the arcanums, inscriptions, leg armors, spellthreads, scopes and the like he
  sells now need level 60 (they asked for 70 or 80), and the enchantments themselves work at 60 (spellthreads,
  Titanium Plating, Earthen Leg Armor and a few others didn't apply below 70-80). Enchanting scrolls still need a
  level 60 item, as in Wrath. Not sold: Dragon's Eyes (Jewelcrafters only) and enchantments only a profession can
  use (fur linings, tinkers, embroideries).

## 2026-12-12: Ignis the Furnace Master joins the Depths

- **Ignis the Furnace Master, wave 140:** a new major boss in the Depths, on his own 10 minute clock. The Firepit
  Champion moves to wave 150. Eight Iron Constructs stand dormant around the rim, and every one Ignis wakes makes
  him 20% stronger while it lives. Tank them, drag them through his Scorched Ground (or catch them in a Scorch or a
  Flame Jet) until they turn Molten, lead them into one of the two blue Coolant Pools to make them Brittle, then
  shatter them. Watch for Scorch (a fire cone that leaves burning ground), Flame Jets (a circle under every Hero)
  and Slag Pot (he seizes a Hero and holds them in his pot: heal them through it, and they come out with 100%
  haste). At 30% the furnace roars: two constructs at a time and faster Scorches.
- **New achievements:** The Furnace Master, Shattered (two constructs shattered within 5 seconds) and Stokin' the
  Furnace (Ignis down within 4 minutes). Lord of the Firepit now asks for all nine majors.
- **The Firepit window** names the right major for every Depths wave again (it had missed Heigan).

## 2026-12-12: Firepit gear pass, level 60 dungeons, heals cost more mana, a smoother Glacial Storm

- **Level 60 dungeons:** at level 60, a dungeon's own gear now drops at item level 95 (it was 80), and level 60
  dungeons are about 20% tougher to match: 20% more health, 18% more damage. Levels 1-59 are unchanged.
- **Heroic dungeons (coming soon):** every Classic dungeon is getting a Heroic mode for level 60, queueable on its own
  or through Random Heroic. Heroic bosses drop item level 120 Epic gear, and they are much harder: about twice the
  health and 50% more damage than normal at 60, a fury that grows after 3 minutes, and one Heroic mechanic each
  (Molten Ground, Shadow Eruption, Shockwave or Searing Brand). They're built and will open soon.
- **Firepit gear pass:** Fireforged gear gives less raw power, so stacked crit and haste no longer run away. A
  piece's bonus effect at item level 120: spell power +300 → +200, attack power +447 → +300, crit and haste
  rating +213 → +85 (a minor effect +71 → +30), armor penetration about a third lower, attack speed 2% → 1%. A
  piece's own stats are about 15% lower. This applies to the gear you already have.
- **Sockets and socket bonuses:** Epic Firepit gear can now drop with a socket (1 in 3), sometimes two (1 in 10), in
  red, yellow and blue instead of only red. A head's first socket is a meta socket. Every socketed piece has a socket
  bonus by its armor: cloth spell power, leather and mail attack power, plate and everything else stamina, growing
  with item level.
- **Titanforged, reworked:** instead of a prismatic socket, a Titanforged piece has one of its stats, chosen at
  random, raised by 35%, shown in green in the tooltip. Now and then (1 in 7) it rolls a third socket. Titanforged
  pieces you already own stay as they are.
- **The Depths end at wave 210:** clearing wave 210 conquers the Depths and ends the run as cleared. Tier II spoils
  now climb from item level 120 at wave 105 to 180 at wave 210.
- **`.firepit gear` and `.firepit tierset`** now give item level 180 by default (12-180), with two sockets per piece
  (`titan`: three).
- **`.teleport` for everyone:** `.teleport <city>` takes you to Orgrimmar, Thunder Bluff, Undercity, Silvermoon,
  Stormwind, Ironforge, Darnassus, the Exodar, Shattrath or Dalaran (short names work: `.tele org`, `.tele dal`). Out
  of combat, and not from a battleground or arena.
- **The Firepit's new window:** the queue now has a tab for each tier: **Tier I, the Arena** (waves 1-105) and
  **Tier II, the Depths** (106-210, opened once you clear wave 105). Each shows its own rules, rewards, your records
  for that tier and how far into it you are; the Depths start from wave 110. The wave tracker shows the tier, five
  pips counting down to the next boss (and whether it's a major), the enemy forces as icons with counts, and your best
  for the tier.
- **Firepit leaderboards:** click a record (or Leaderboard) for the tier's board by group size. Each row is a run,
  naming everyone who was in it. In the Arena, runs that cleared wave 105 from wave 1 rank first, fastest clear on
  top; in the Depths, the deepest wave wins, then the fastest time below. Each Hero appears once, on their best run,
  and your own best is pinned at the bottom. Your old records carry over.
- **The Arena:** the Firepit's ring and its announcements now call it the Arena.
- **The Depths pick up the pace:** past wave 105, a major boss now comes every 10 waves (120 Lord Marrowgar, 130,
  140...) instead of every 15, and a boss's spoils every 10 waves (110, 120, 130...). The Firepit Champion moves from
  wave 135 to 140. Waves up to 105 are unchanged.
- **Heigan the Unclean, wave 130:** the Plague Dancer joins the Depths' majors. Six sections ring his platform,
  numbered clockwise from 1 at the entrance. On the floor he brands Heroes with plague puddles, locks Ruptures toward
  his target and lays Rot Clutches near the rim; Sludgeguards, Plague Attendants and Rot Grubs join in. Then he
  dances: stand in the section lit blue as every other one erupts, a step every 4 seconds (The Sweep, Around the
  Ring), and at 40% The Last Dance, faster, with a hold ("Again!") and a turn back across the seam. Every warning of
  his is a new toxic green. Two achievements: The Unclean, and Across Six, Back to One (no one caught by an
  eruption). Lord of the Firepit now asks for all eight majors.
- **Ignite fixed:** Ignite's damage is a share of a crit that already carries all of your bonuses, but each tick
  was then given those bonuses (and a tank's, and a rune's) a second time, so it hit two to three times as hard as it
  should. It no longer does. Fire Mages lose the most, and so does Phoenix Wake, since Ignite's damage fed the Wake.
- **Shattered Sun toned down:** it was well ahead of every other caster rune. The Eclipse's shatter now deals 45% of
  your spell power instead of 90%, Sear and Moonfrost can no longer crit (they are a share of a hit that already
  rolled its own crit), and its Fireball bonus is lower (Fireball deals 1.3 times its damage with the rune, down from
  1.83).
- **Phoenix Wake trimmed:** the Wake as Rise of the Phoenix ends now deals 50% of the damage you dealt in the window
  instead of 60% (Phoenix Fury 75% instead of 90%), and Fire Blast's bonus with the rune is 1.75 times instead of 2.
- **Glacial Storm (Arctic Ascension):** its cooldown is 6 sec instead of 8, and each Glacial Storm you summon takes 5
  sec off Glacial Guardian's cooldown, so the Guardian comes back about twice as often.
- **Healing spells cost more mana:** heals, heals over time and shields cast on others now cost 50% of their original
  mana cost, up from 35% (about 43% more). Every other spell still costs 35%.
- **Glacial Storm:** the tornado's swirl no longer jumps back every second: it now flows on smoothly (also Arctic
  Ascension's swirl, the Glacial Guardian's and every effect built the same way, such as the Fel Storm).
- **Shattered Sun with a second rune:** the Dawn's Fire and the Dusk's Frost bonus (Midsummer, Midwinter included)
  now raise only your own spells, never another rune's hits. With Phoenix Wake bound too, the bonus landed on the
  Pyroblast, again on the Phoenix's dive (a copy of that Pyroblast) and again on the Wake (a share of both), which
  multiplied it several times over.
- **Phoenix Wake's Fire Blast:** a charge coming back (its recharge, Pyromaniac's refund) now always clears the
  button. It could stay greyed out on cooldown with a charge ready, mostly when the charge came back near the end of
  the cooldown or when a lower rank of Fire Blast sat on the bar.
- **Training dummies have armor:** a dummy now takes the armor of a creature at your level, like the Firepit's
  enemies and bosses, so physical hits (auto attacks, weapon strikes) show the same numbers on both. Before, it had
  almost none, and physical hits looked about 40% bigger on it than on a boss.

## 2026-12-11: Phoenix Wake reworked, new rune: the Flame Speaker

- **Phoenix Wake reworked into a single-target burst rune** (your Phoenix Wake options were reset; pick them again):
  - **Kindling:** Fireball (2, a critical hit 3) and Fire Blast (3) build Kindling, up to 10.
  - **Fire Blast** holds 2 charges, and a critical Fire Blast gives Hot Streak.
  - **Pyroblast** spends all your Kindling for 10% more damage each. At full Kindling it calls the Phoenix, which
    dives onto your target for as much again.
  - **Combustion becomes Rise of the Phoenix** (2 min), taught even without Combustion. For 12 sec your Fire spells
    always crit, Kindling is full and never spent, Fire Blast recharges 4 times as fast, and every Pyroblast calls
    the Phoenix. As it ends, the **Phoenix Wake** deals 60% of the damage you dealt each enemy in the window.
  - Phoenix Strike, Phoenix Flames, the Nest and Phoenix Flight are gone. There are 15 new options.
- **New rune: the Flame Speaker (Fire, ranged AoE):**
  - **Words of Flame:** each Flamestrike lays a burning Word of Flame (12 sec, 3 at once).
  - **Blast Wave** makes every Word near you erupt and grow.
  - **Living Bomb:** a Living Bomb exploding in a Word spreads to another enemy.
  - **Dragon's Breath becomes the Inferno Sermon** (1.5 min): a cone of fire that lays a Word, then 10 sec of
    instant Flamestrikes and Words burning twice as fast.
  - 15 options: wider, more or longer-burning Words, chained eruptions, pillars of fire, and a closing Final Word.

## 2026-12-11: Bone Spikes, Arctic Ascension visuals

- **Glacial Storm shows again, Glacial Guardian's ice fixed:** the storm's spin had cut its animation short and the
  game stopped drawing it; the Guardian's crystals no longer show holes or turn tan in sunlight.
- **Fewer casters in the Firepit:** at most one enemy caster is up at a time until wave 30, and two after (it was two,
  three, then four, and caster paladins didn't count toward it). The rest of the wave are fighters.
- **Elune's Guardian nerfs reverted:** the Lunar Owls are back to 75% of the Starfire that called them, critical
  strikes included (Twilight Hunt's owl 65% of the Wrath, Command the Hunt 25% of spell power, Exposed Prey 50%).
- **Bone Spikes nerfed:** Lord Marrowgar's Bone Spikes now have a flat 1 million health, alone or in a group (no
  longer a share of his health, which grew with your group). A spike that misses everyone has 1.5 million.
- **Arctic Ascension visuals fixed:** the Glacial Storm tornado now shows as a solid, spinning funnel of ice (it was
  nearly invisible in daylight, leaving only a ring on the ground), and the Glacial Guardian is held together by its
  swirl of snow, a frosted vortex below it and glowing eyes (it looked like loose chunks of ice).

## 2026-12-10: Ember Sparks from the Firepit, Hit Chance on gear, caster rune fixes

- **Firepit Ember Sparks:** every Hero in the run earns 25 Ember Sparks for each wave cleared and 200 for each boss
  killed. Collect them from the end-of-run chest. If you leave without collecting them, they are still added to your
  account, and the Keeper mails you a letter saying so.
- **Hit Chance** is a new white stat on Firepit spoils ("+2% Hit Chance"). Melee and ranged damage dealers' pieces
  from item level 40 can roll it with stamina and their main stat. It adds to melee, ranged and spell hit chance.
- **Hellfire Imps (Firepit) nerfed:** they now deal half as much damage. Their nonstop Fireballs from range
  shredded Heroes.
- **Mana Leeches (Firepit) nerfed:** they now deal 40% of their old damage, their Mana Burn and the Arcane
  Explosion they set off as they die alike. A pack killed together no longer stacks deadly explosions.
- **Lord Marrowgar (Firepit wave 120) is much harder:**
  - Twice the health with a group (3.5x a major boss's), 15M alone (was 11M).
  - His blows hit about 30% harder: Bone Slice 90% of your health alone (130% shared), Coldflame 40% (burning
    10% a second), Bone Storm charges 60%, his wall charges 80%, orbiting spikes 45%, the burning ring 15%.
  - Bone Spikes have 10% of his health, and a spike that misses everyone has 15% (and looks bigger): take the
    hit, or leave a tougher spike. Being Impaled now takes 35% of your health, and in a
    group it stuns you too.
  - He now moves: he walks in to his tank and follows them. Before, he could strike anyone within about 19 yd
    from where he stood.
  - Bone Storm is longer, more frequent and faster: the phase now runs from 2:00 to 5:15 (was 2:15 to 4:45),
    with six sequences of six charges, one every 30 sec. He dashes much faster, each route previewed 1.2 sec
    (was 2), and his path is wider (5 yd either side). The Graveyard Rises begins at 5:15 (5:15, 6:00, 6:45).
  - **Calcification:** if he is still above 75% when Bone Storm begins, 50% when The Graveyard Rises begins, or 25%
    when The Last Bone Storm begins, he gains a stack of Calcified Bone for the rest of the fight: 20% harder
    blows and 10% less damage taken each.
  - **Risen Bones:** every 30 sec each Bone Spike on the floor raises a Risen Skeleton that walks to him. Each one
    that reaches him heals him 2% and makes his blows 5% harder for the rest of the fight.
  - **Coldflame Cross:** from The Graveyard Rises on, his Coldflame runs four ways from him at once.
- **Elune's Guardian nerfed:** Lunar Owls no longer copy the Starfire's critical strike. They dive for 65% of the
  Starfire's damage before its crit bonus (was 75% of the crit hit; Moonpiercer 78%, was 90%), Twilight Hunt's owl
  for 57% of the Wrath before its crit (was 65%), Command the Hunt deals 19% of your Arcane spell power (was 25%) and
  Hunter's Pursuit's Exposed Prey 38% (was 50%).
- **Fixed: talents that strengthen a buff did not reach it while it was up.** Frost Warding's Ice Armor, Improved
  Devotion Aura, Demonic Aegis's Demon Armor and every other such talent now update the buff the moment the talent
  arrives (a level-up roll, a reroll) or leaves, instead of waiting for it to run out: the tooltip said 840 armor and
  the buff gave 560.
- **Soul Rending reworked:** it healed a share of all the damage you dealt (12% at rank 3, 24% in Fel
  Metamorphosis), so a big pull healed far past anything a healer could do. Now your attacks and spells have a 15%
  chance to heal you for 1% / 2% / 3% of your maximum health by rank, twice as much in Fel Metamorphosis, at most once
  every second.
- **Fixed: Death Knight abilities now grey out on your action bars while their runes are spent, and light up again
  the moment the runes are back.** The game's own rune timers never marked a Hero's runes as ready, so the
  buttons never changed. The server now tells your add-ons which runes are ready. This works on Blizzard's bars
  and ElvUI's. Update the server, client patch and add-ons.
- **Firepit affixes are harder in the Depths (after wave 105).** Every affix except Falling Debris deals 50% more
  damage and comes 25% more often. Fortified enemies have 50% more health instead of 25%. Necrotic stacks once a
  second instead of every 1.5 sec, up to 70% less healing instead of 50%.
- **Falling Debris drops fewer circles:** one beside the circles under each Hero instead of three, so there is
  less rubble in the way. It works the same in the Depths.
- **Rupture is easier to read:** it no longer covers the whole floor in warnings. Only the next section to erupt is
  marked, and its warning appears as the one before it goes off, so you can still see everything else on the floor.
  Each section now gets the same 3 sec warning as the first.
- **Wildcard talent fixes:** Predatory Strikes and Heart of the Wild now roll for any Hero with Cat Form, Bear Form
  or Dire Bear Form (they needed a finishing move, and Heart of the Wild only rolled for casters). Marked for Death
  now needs a real Hunter shot (Distracting Shot no longer counts), and Longevity needs Bestial Wrath, Intimidation
  or a pet (Wing Clip and Concussive Shot no longer count).
- **Wildcard: nothing absurdly rare any more.** A targeted reroll now has bad-luck protection: every Eye you spend
  hunting one ability or talent raises its chance on the next try, and it is guaranteed by 300 Eyes. Your progress
  is kept until it comes or you hunt something else, and one targeted reroll can now spend up to 300 Eyes. Normal
  rolls are flatter too: nothing is less than half as likely as the average, teleports and conjures are a quarter as
  likely (were a tenth), and talents for everyone come 40% of the time (was 30%).
- **Wildcard: talents with odd requirements fixed.** Talents that work for anyone no longer need an unrelated
  ability to roll: Soul Rending, Desperate Instincts, Demonic Tactics, Demonic Resilience, Fel Vitality, Endurance
  Training, Thick Hide, Survival of the Fittest, Martyrdom, Heightened Senses, Quick Recovery, Divine Purpose and
  Prey on the Weak now roll for your role. Melee-swing talents (Flurry, Vengeance, Bloody Vengeance, Unleashed Rage,
  Furious Attacks) roll for any Melee or Tank. Talents with a bonus for everyone on top of a class-specific part
  (Malediction, Enlightenment, Backlash, Blood Frenzy...) roll for your role even without that class's abilities.
- **Wildcard: general talents reach every class.** Impale and Annihilation now raise every melee ability's crits,
  Mortal Shots every ranged ability's, Genesis every periodic effect, Empowered Rejuvenation every heal over time,
  and Tidal Mastery every heal, not just their own class's.
- **Phoenix Wake: Fireball comes back after Ascension:** when Ascension ended, the button that had become Phoenix
  Flight vanished from the action bar instead of turning back into Fireball. It now turns back into Fireball (the
  same fix covers every rune ability that stands in for another on the bar).
- **Heart of the Wild rolls again:** Heart of the Wild could not roll until you had Predatory Strikes at 3/3, a
  leftover talent-tree arrow. Talents no longer need the talent above them in the old tree (Expose Weakness, Nature's
  Grace, Primal Gore, Lethality and others too), except one that improves the talent it names (Improved Icy Talons
  still needs Icy Talons).
- **Burnout and Furor roll for more Heroes:** Burnout and the other talents for all spells now count spells that deal
  their damage or healing through the spells they trigger (Arcane Missiles, Penance, Hurricane, Tranquility and the
  like), so knowing one of those is enough. Furor no longer needs a Rage or Energy ability (its Rage and Energy come
  with the form) and rolls with Moonkin Form too.
- **Targeted reroll can aim at anything:** The targeted reroll now lists every ability and talent you don't have, not
  only what your next roll can give. What the roll can give comes at its usual odds; anything else comes less often
  (half an average entry's chance each try, greyed in the list), and the 300-Eye guarantee still covers it. An ability
  still needs your level for it.
- **Firepit tanks hold aggro, enemy casters hit softer:** Firepit enemies stay on the tank: the tank's threat lead
  (150% of anyone else's) was only set as an enemy came in or a wave started, so one big hit pulled it off for good.
  It is now kept up every second while the tank lives. Enemy casters' spells in the Firepit hit for half as much at
  most (1.5 of their melee swings a hit, half a swing a tick); bosses and affixes are unchanged.
- **Splintered Crown rebuilt for single target:** the crown's power is now your Frostbolt itself, the average of its
  recent hits. Every talent, bonus and critical strike that grows your Frostbolt now grows the whole crown with it,
  where before it only followed your spell power. Each crown Icicle deals 27% of that and shatters onto nearby enemies
  for 5%. The area options are lower to match: Howling Icicles, Cone of Icicles, Hailstorm and Frozen Field 6%, Icy
  Grasp and Frost Shards 20%. For packs, Shattered Sun is becoming the area rune.
- **Elune's Guardian nerf softened:** the owl cut is now 15% instead of 25%. Lunar Owls dive for 74% of the Starfire's
  damage before its crit bonus (was 65%; Moonpiercer 89%), Twilight Hunt's owl for 65% of the Wrath (was 57%), Command
  the Hunt deals 21% of your Arcane spell power (was 19%) and Hunter's Pursuit's Exposed Prey 43% (was 38%). Owls
  still don't copy the Starfire's critical strike.
- **New rune: Arctic Ascension (Frost, ranged):** Blizzard becomes **Glacial Storm**, a raging tempest of ice that
  rides through enemies for 12 sec, striking every enemy near it each second for 15% of your spell power and stacking
  **Frostbite** (3% more damage taken from you, up to 12%). Summon Water Elemental becomes **Glacial Guardian**, an
  ice colossus that crashes down on a group, freezes it, drags it back to its feet every 3 sec, keeps your storms on
  it, and shatters for 15% of everything you dealt them. Deep Freeze becomes **Arctic Ascension**: for 20 sec you rise
  in a crown of ice while a new storm falls on the enemies every 5 sec. The rune teaches all three buttons, even if
  you never had the spells. 15 options across the Storm, the Guardian and the Ascension.
- **Firepit tier sets supercharged:** every tier set piece now has a prismatic socket, as a Titanforged piece does,
  and keeps its green effects (a bonus effect and a minor one, as any Epic spoil). With its higher item level and
  Tier II stats, each piece now beats a Titanforged piece with effects, before its set bonuses. `.firepit tierset`
  pieces now come with their effects too. Pieces you already have get the socket.
- **Armored to the Teeth** can now be rolled: Melee and Tank Heroes get it as a general talent, as they do Bladed
  Armor. It never came up before.
- **Brilliant Scholar (4 pieces):** now reduces your spells' global cooldown by 50%, down to 0.5 sec (was +5% spell
  haste).
- **Caster Legendary Runes:** a spell that kills its target now still sets off the rune's splash on the enemies
  around it.
- **Arcane Mind:** Mind Unbound now needs Evocation, as every other replacement ability needs its base.
- **Replacement abilities count as what they replace:** when one Legendary Rune replaces an ability, your other
  runes now react to the replacement as they did to the original:
  - Phoenix Strike counts as Fire Blast and Phoenix Flight as Fireball, for the Shattered Sun, the Duelist and
    Ember's Wrath.
  - Ball Lightning and Storm Lance count as Lightning Bolt and Earth Shock for the Magma Heart.
  - Pistol Shot counts as Arcane Shot for Trueshot, the Wild Hunt, Elune's Guardian and the Wildfire Trapper.
    Trueshot's shot counts as Aimed Shot for Elune's Guardian.
  - Void Lash counts as Mind Flay for the Hollow Congregation.
  - Spell Sigil counts as Sigil of Chains for the Soul Reliquary.
  - Scarlet Benediction's heals count as Binding Heal, Renew, Prayer of Healing and Greater Heal or Holy Light, for
    the Silver Aegis, the Seraphic Form, Guiding Light and the Wellspring. Reversion counts as your Renew wherever a
    rune looks for one.
  - Dawn Vow counts as Beacon of Light for Scarlet Benediction, and Challenge as Righteous Defense for the Sworn
    Aegis.
- **Ashen Winds (Firepit) reworked:** the gust no longer pushes anyone, so it no longer stops your casts. The three
  ember lanes now show where it will blow; 5 sec later it burns down them for 6 sec, 6% of your health a second to
  anyone standing in one. Step out of the lanes and keep casting.
- **Firepit enemies no longer knock you back** with their own spells (Knock Away, War Stomp and the like): those are
  not cast in a run. Bosses' and affixes' knock-backs stay, and are always marked on the floor first.
- **Client crash fixed (ERROR #132 near some humanoid NPCs, e.g. in Trial of the Champion):** the patched skin table
  had its rows out of the order the game reads them in. Update your client to get the fix.
- **Vengeful (Firepit) reworked:** every enemy you kill now sends a ghost after you from the arena's edge. Ghosts
  can't be targeted, slowed or stunned, but they move at half speed, so keep moving. One that reaches you deals 20%
  of your health and is gone; one that doesn't catch you within 15 sec fades. Only 5 ghosts can be out at once: a
  kill while 5 are hunting sends none. After wave 105, in the Depths, there is no limit. The old timed ghost is
  gone.
- **Astral Horizon reworked (Astral Charges):** Place Star is gone and Arcane Barrage is back on your bars. Each
  Arcane Blast that hits gives an Astral Charge (up to 5), and each Arcane Missiles channel you finish gives 1. Every
  charge shows as a small Star circling you. Arcane Barrage spends them all: 25% more damage per charge, and with any
  charge it also hits every other enemy within 8 yards for 50% of its damage. A Barrage that spends 5 leaves a
  Starburst on its target, which bursts 2 sec later for 25% to every enemy within 10 yards. While Arcane Power is up,
  Barrage counts as fully charged and spends nothing; the rune teaches you Arcane Power if you don't have it. All 15
  options are new, and your Astral Horizon picks have been reset.
- **Arcane Mind:** Arcane Blast, Arcane Missiles and Arcane Barrage deal 15% more. While Mind Unbound is up, Arcane
  Blast also hits every other enemy within 10 yards of its target for 50%. Arcane Missiles is now your spell for the
  bottom of your mana: at 20% mana or less (40% with Steep Descent), or in Mind Unbound, it deals 30% more, and only
  there do its missiles give mana back (never above that line). Blast until you reach the bottom, then Missiles.
- **Arcane Mind with Astral Horizon:** Arcane Barrage gives 2% of your mana back for each charge it spends, Mind
  Unbound counts as Arcane Power, and each Arcane Blast during it gives 2 charges.
- **Spells cast from the hands:** missiles (Arcane Missiles, Frostbolt and the rest) now leave the caster's hands
  instead of their feet on every HD character model.
- **`.firepit tierset <set> [item level]`** is now open to every player, as `.firepit gear` is: it gives you the 8
  pieces of a Firepit Tier II set (contender, guard, scholar, medic or sniper).
- **Character window with ElvUI:** the window now has an ElvUI look when ElvUI is on. Your title no longer covers
  your level, race and class, and the Equipment Manager (gear sets) button is back beside it.

## 2026-12-10: The Affix Compendium: sixteen new Firepit affixes

Every Firepit affix has been replaced. The rotation now draws from these sixteen, each with its own icon on the wave
tracker (hover it to see what it does):

- **Molten Ground:** every 20 sec a Hero is marked; 3 sec later a lava pool forms where they stand and burns for 20
  sec. Take it to the edge.
- **Inferno:** every 30 sec a firestorm crosses the arena along a marked path. It burns and knocks you aside.
- **Vengeful:** every enemy you kill sends an untargetable ghost after you from the arena's edge. Outrun it: it hits
  for 20% of your health if it reaches you, and fades after 15 sec. (Reworked later the same day; see the top.)
- **Burning Trail:** every 24 sec a Hero scorches the ground under them for 8 sec. The fire stays until the wave
  ends.
- **Necrotic:** enemy melee attacks (bosses' too) stack a poison: 2% less healing received a stack, 50% at most.
- **Fortified:** the wave's enemies have 25% more health. Bosses don't.
- **Blazing Winds:** every 40 sec everyone burns for 8% of their health each second for 8 sec.
- **Eruption:** every 30 sec a quarter of the ring erupts and keeps burning for 15 sec.
- **Stampede:** every 28 sec a gate rattles and a war beast charges down the marked lane 5 sec later.
- **Falling Debris:** every 26 sec burning wreckage lands in marked circles and leaves rubble for 15 sec.
- **Ashen Winds:** every 35 sec drifting embers show a gust's direction; 5 sec later it pushes everyone across the
  arena for 6 sec. You can still run against it.
- **Rupture:** every 32 sec the floor cracks in three and erupts in turn, 3 sec apart, throwing you into the air.
  Step into the part that has already gone off.
- **Marked for Destruction:** every 30 sec a large circle appears under a Hero and detonates 5 sec later, its damage
  split among everyone inside. If nobody is inside, everyone takes damage.
- **Soul Tethers** (groups only): every 25 sec two Heroes are tethered for 8 sec and burn while more than 10 yards
  apart.
- **Flame Jets:** every 22 sec vents on the wall glow, then fire streams toward the middle for 6 sec.
- **Shattered Ground:** every 26 sec a large area cracks, then collapses into a burning crater for 15 sec. Anyone
  caught is slowed.

Gone: Cinder Winds, Searing Brand (the Forgewarden still uses it), Emberfall, Bolstering, Cinder Shield, Ashen Echo,
Volatile Remains, Shackling Chains, Burning Pursuit, Cracked Earth, Vengeful Flame and Flamebound.

## 2026-12-10: Onyxia reworked, tier sets at item level 130

- **Firepit tier sets start at item level 130.** Every Firepit Tier II tier set piece is now item level 130 at
  least (10 above the spoil it replaces). Pieces you already own show the new item level and armor but keep the
  stats they dropped with. Clear your `Cache` folder if a tooltip still shows the old item level.
- **Onyxia moves.** She now follows her tank between her breath sequences instead of standing rooted at the middle,
  and goes back to the middle for each bait.
- **Searing Spit:** every 9 sec she spits fire at the Hero farthest from her (two from 5 Heroes): a 6 yard circle,
  2.5 sec to get out. Standing at range is no longer safe.
- **Eggs everywhere.** The four nests are gone. Her eggs now cover the whole floor (more with more Heroes), and
  anyone who steps on one hatches a whelp that goes straight for them. Her bait breaths hatch the eggs in their
  lane. Every 30 sec a few new eggs are laid. Watch your feet during dives and the dance.
- **Brood Commanders** no longer channel on a nest. They charge in through the gates and fight (0:20, 2:40, 5:05,
  7:40), and they don't wait for the last one to die. While a commander lives, Onyxia takes **25% less damage** and
  every enemy deals **5% more**, for each commander alive. Kill them fast. Brood's Vengeance is gone.
- **Searing Dives:** in The Pit Ignites she takes off and races down the lanes: 3, then 4, then 5 lanes in a row,
  each shown 2 sec before she dives down it, then Landing Crush.
- **The Safety Dance** replaces the Royal Hatch (5:05): she rises and the floor erupts in four strips. Only the
  **blue** strip is safe, and it marches across the arena and back, faster in the second half. She lands exposed.
- **Royal Warders** are gone.
- **Achievement:** Egg Smasher is now **Walking on Eggshells**: defeat Onyxia in the Firepit without anyone stepping
  on one of her eggs.

## 2026-12-10: Firepit control on the floor, Mending Embers gone

- **No more stuns, silences or interrupts on you in the Firepit.** Every enemy ability that would stun, silence or
  interrupt you now lays a coloured zone on the floor instead, and lands 2 seconds later on anyone still standing in
  it: **yellow** stuns, **blue** silences, **purple** interrupts your cast (and locks that school for 3 sec). Step out,
  or stop casting in the purple.
- **Mending Embers is gone** from the affix rotation.

## 2026-12-10: Righteous Fury for every ability

- Righteous Fury raises the threat of every ability and attack (melee, any school), not only Holy spells
  (`hero_resources.cpp`, `patch_spells.py`). Its tooltip says so.

## 2026-12-10: Rune AoE uncapped

Every rune's area hit now reaches every enemy in its range. Nothing stops at 2, 3, 5 or 8 targets any more.

- **No more target caps.** Sweeps, cleaves, splashes, bursts, pierces, arcs, bounces, ground effects, spreads and
  links all hit every enemy in their reach. This covers melee, ranged, caster and tank runes alike. Single-target
  effects that pick one other enemy (a Wraith's bounce, the Conduit's arc, a claw's second strike) stay single.
- **Options that only added targets now do something new:**
  - Thundering Crescendo: the Crescendo Wave deals 50% more to the other enemies it hits.
  - Flame Pistol: Fire Blast's powder explosion deals 60% more.
  - Bloodbound Court: the rune's own damage to linked enemies is 25% higher.
  - Shadow Cleave, Umbral Sweep, Silver Wings, Legion's Rebuke: keep their bigger share of the damage.
  - Wide Trajectory, Packbreaker, Wide Communion and Reverberating Impact: keep their other effects.
- **Options that bounced to a few more enemies now bounce to all of them:**
  - Long Ricochet, Forked Conduit, Chain Fulmination, Wildfire Claws, Firestorm Pounce and Marked Ricochet.
  - Avenger's Return, Echoing Barrage, Spellcleave, Living Flames, Marked Finale and Barrage Glaives.
  - Conductive Pool: Chain Lightning jumps to every enemy in its reach while your Lava Pool lasts.
  - Scattering Volley: Multi-Shot hits every enemy in its reach, with a beast at each.
- **Tooltips and the rune panel** no longer say "up to N enemies".

## 2026-12-10: The Shattered Sun, reworked: Dawn, Dusk and the Eclipse

The Shattered Sun drops Sunshards. It now plays as a rhythm: a sun turns over you, and you ride it.

- **The sun.** Your first Fire or Frost spell raises it and shatters it at once. Then it turns between Dawn and
  Dusk, 8 seconds each, with a 2 second Eclipse between them. Out of combat for 6 seconds, it sets.
- **Dawn.** Your Fire spells deal 25% more and Fireball casts 20% faster. Fireball and Fire Blast sear their target
  and every enemy within 8 yards for 15% of their hit.
- **Dusk.** Your Frost spells deal 25% more and Frostbolt casts 20% faster. Frostbolt and Ice Lance strike their
  target again as Moonfrost for 30% of their hit.
- **The Eclipse.** The first Fire or Frost spell you cast in it shatters the sun: 90% of your spell power to every
  enemy within 10 yards of its target. Its school picks what comes next: Dawn after a Fire spell, Dusk after a
  Frost one. Frostfire Bolt counts as both. Stay in the half you like, or swing between them.
- **Steer it.** Fire Blast and Ice Lance push the sun 3 seconds on, once each Dawn or Dusk, so the Eclipse lands
  when you want it.
- **15 new options** in three slots: Dawn (Kindling Dawn, Blazing Dawn, Wildfire Dawn, Warm Dawn, Midsummer), Dusk
  (Deep Dusk, Howling Dusk, Shattering Dusk, Twilight Ward, Midwinter) and Eclipse (Long Eclipse, Burning Ice, Total
  Eclipse, Orbiting Shards, Frostfire Eclipse).
- **Your Shattered Sun picks are reset** so you can choose again.

In the simulator, the Shattered Sun's best build went from 7,300 to 9,800 DPS on a single target, and from 22,000
to 20,000 on a pack (the old shards spread too far).

## 2026-12-09: Astral Horizon, reworked: Place Star, beams and the Astral Field

Astral Horizon drops the Arcane Orb. You now draw constellations on the battlefield.

- **Arcane Barrage becomes Place Star.** It holds 3 charges, each back in 8 seconds. It strikes your target for
  50% of your spell power and sets a Star at the next corner of a triangle around it for 24 seconds (up to 3; a
  new one replaces the oldest). It also clears Arcane Blast's stacks.
- **Stars fire on their own.** Each Star fires a bolt every 2 seconds at your target, or at the nearest enemy.
- **Beams and the Astral Field.** Two Stars link with a beam that burns every enemy touching it twice a second.
  Three close the Astral Field, which burns every enemy inside every second and slows them by 30%.
- **Arcane Blast calls the Stars.** Arcane Blast on an enemy in the Field or on a beam makes every Star fire a bolt
  at it.
- **Arcane Explosion collapses a Star.** Cast within 8 yards of a Star, it collapses the nearest one: a burst on
  every enemy within 10 yards, and a charge of Place Star back.
- **15 new options** in three slots: Stars (Wandering Stars, Fourth Star, Orbiting Stars, Gravity Stars, Bright
  Stars), Lines (Binding Beams, Sharp Angles, Tethered Beams, Focusing Lens, Wide Field) and Collapse (Grand
  Collapse, Lingering Collapse, Supernova, Reforming Stars, Stellar Fuel).
- **Your Astral Horizon picks are reset** so you can choose again.

In the simulator, Astral Horizon's best build went from 14,200 to 19,300 DPS on a pack and from 4,700 to 10,100 on
a single target.

## 2026-12-09: Arcane Mind, reworked: Pressure and Mind Unbound

Arcane Mind drops Insight. It now plays as a mana game: the lower your mana, the harder you hit.

- **Pressure.** Your Arcane damage is up to 60% higher as your mana falls, all of it at 20% mana or less. The
  buff shows the bonus, and the rune tracker shows it as a bar.
- **Arcane Blast burns your mana.** It burns 4% of your maximum mana, 1.5% more for each of its stacks, and can't
  be cast without it. Arcane Explosion burns 2% and deals 150% more.
- **Steer it back.** Arcane Missiles costs no mana, and each missile gives 3% of your mana back. Arcane Barrage
  spends 15% and clears Arcane Blast's stacks.
- **Evocation becomes Mind Unbound** (1 minute cooldown; you get it even without Evocation). It restores all your
  mana. For 10 seconds your Arcane spells cost nothing, Arcane Blast is instant and echoes for 100% of its damage,
  and Pressure holds at 60%.
- **15 new options** in three slots: Pressure (Steep Descent, Brink, Overdraw, Last Reserve, Deep Focus), Steering
  (Splitting Missiles, Echoing Barrage, Siphoning Explosion, Deep Barrage, Restful Missiles) and Unbound (Long
  Unbound, Perfect Echo, Unbidden Mind, Collapse, Mind Rush).
- **Your Arcane Mind picks are reset** so you can choose again.

In the simulator, Arcane Mind's best build went from 8,800 to 19,100 DPS on a pack and from 5,100 to 10,300 on a
single target.

## 2026-12-09: Phoenix Wake, reworked: Phoenix Strike, Phoenix Flames and Ascension

Phoenix Wake no longer waits on an Ember. It changes how a Fire Mage plays:

- **Fire Blast becomes Phoenix Strike.** It holds 2 charges, each back in 12 seconds. A phoenix dives onto your
  target: 150% of your spell power to it and 60% to every other enemy within 8 yards, all of them burning.
- **Phoenix Flames.** Each Phoenix Strike makes your next 2 Pyroblasts or Flamestrikes instant (up to 4 saved). An
  instant Pyroblast sets its target burning, and Pyroblast deals 50% more to a burning enemy. An instant
  Flamestrike leaves a Phoenix Nest that burns everything in it for 6 seconds.
- **Fireball keeps it going.** A critical Fireball brings your next Phoenix Strike 2 seconds sooner.
- **Ascension.** Every 6th instant Pyroblast or Flamestrike, you become the phoenix for 8 seconds. Phoenix Strike
  recharges twice as fast, and Fireball becomes **Phoenix Flight**: an instant surge 10 yards ahead that burns
  every enemy in your path, usable while moving. When the form ends, you burst in **Rebirth** on every enemy
  within 10 yards.
- **15 new options** in three slots: Strike (Third Talon, Broadwing, Searing Talon, Twin Phoenix, Hot Scorch),
  Flames (Spreading Burn, Nest Call, Living Flames, Cleaving Pyre, Eternal Flame) and Ascension (Long, Swift and
  Endless Ascension, Scorched Path, Healing Ashes).
- **Your Phoenix Wake picks are reset** so you can choose again.

In the simulator, Phoenix Wake's best build went from 14,200 to 18,200 DPS on a pack and from 4,500 to 7,000 on a
single target, and its first Phoenix Strike lands the moment the pull starts.

## 2026-12-09: Casters open the pull hot

Melee runes pay out on the first swing; ten caster runes needed 8 to 12 seconds of dots and summons before they did
anything. Now, after 3 seconds out of combat, each of them readies an **opener** for the next pull (lost if you don't
use it in the first 15 seconds):

- **Penitent Flame:** your first Holy Fire lights the Flame at full Fervor and absolves at once, keeping the Fervor.
- **Exorcist:** your first Exorcism fills your Sanctity, so the first Judgement detonates for full.
- **Infernal Legion:** the first Wild Imps you call bring 4 more.
- **Hollow Congregation:** your first Mind Flay calls 3 Hollow Echoes at once.
- **Deathcaller:** the first Wraith you raise raises 5.
- **Elune's Guardian:** your first Starfire calls 3 owls.
- **Hungering Rift:** your first Shadow Bolt or Death Coil opens a Rift on an enemy without one, even without your
  Corruption, and it lashes at once.
- **Thousand Whispers:** the first Whisper you add lands 8.
- **Astral Convergence:** your first Starfire collides even without Sunlight.
- **Soul Harvest:** your Soul Fragments refill to 10 out of combat, ready for the first reap.

In the simulator, these runes' damage over the first 5 seconds of a pack pull went from 400 to 2,500 DPS to
1,400 to 22,000. Exorcist, Infernal Legion and Penitent Flame now open as hard as melee does.

## 2026-12-09: The Splintered Crown, reworked: Frostbolt builds, Ice Lance spends

- **Frostbolt fills the crown.** A Frostbolt that hits looses 2 Icicles at its target (20% of its damage each) and
  adds 2 Splinters to your crown, 4 on a critical strike. With the crown already full (15), a Frostbolt looses 2 more
  Icicles instead, so nothing is wasted.
- **Ice Lance spends it.** Ice Lance looses the whole crown: an Icicle for each Splinter, 40% of your power each, and
  every one shatters onto every enemy within 8 yards of the target. A pack now takes far more than one enemy.
- **A full crown keeps you going.** Loosing a full crown makes your next Frostbolt instant, and it adds 4 Splinters.
- **Blizzard refills the crown.** Each second of its channel adds 2 Splinters: Blizzard, Ice Lance, repeat.
- **No more slow start.** Out of combat the crown refills itself in 3 seconds, so every pull opens with a full crown.
- **Ice Lance no longer builds the crown,** and Frostbite is now part of the Deepening Frostbite option only.
- **The options follow the new crown.** Brittle is now **Shatter**: your Icicles and shatters deal double damage to a
  rooted or frozen enemy, and 50% more to one below 35% health. Hailstorm makes Blizzard add 3 Splinters a second,
  Cold Front makes the next 3 Frostbolts instant, Avalanche and Shatterpoint raise the crown's Icicles and shatters,
  and Refreeze and Frozen Field trigger on a full crown. Your picks are kept.

## 2026-12-08: Damage spells cast 35% faster

- **Every damage spell with a cast time now casts 35% faster.** Frostbolt, Fireball, Shadow Bolt, Lightning Bolt,
  Wrath, Starfire, Smite, Mind Blast, Chaos Bolt, Lava Burst, Steady Shot and the rest all apply for every Hero.
  It is not tied to a role. A 2.5 sec Frostbolt now casts in 1.63 sec, and a 3.5 sec Pyroblast in 2.28 sec.
- **Heals keep their cast times.** So does any spell that both damages and heals, and channeled spells (Arcane
  Missiles, Mind Flay, Blizzard) are unchanged.

## 2026-12-08: Emberforge Engine 0.30: safer exits and logins

- The Emberforge Engine (the launcher's `d3d9.dll`) no longer touches the game's connection to the server while the
  game is starting it, logging out or quitting. It used to re-attach its listeners every frame, even while the game
  was tearing the connection down, which can crash the game on exit (and sometimes at launch). If the game still
  crashes, `Emberforge.log` now records what the engine did with the connection just before.

## 2026-12-08: 109 talents can roll again

- **109 talents that could never be rolled now can.** Each now rolls when it is useful to you:
  - **Talents for what an ability makes** roll with that ability: Survival of the Fittest, Natural Reaction and
    Protector of the Pack with Bear Form; Epidemic with Icy Touch or Plague Strike; Improved Poisons with Poisons;
    Elemental Weapons with a weapon imbue; the totem talents with their totems; and Demon Hunter and Monk talents such
    as Dancing with Fate, Agonizing Flames, Fast Feet and Upwelling with their abilities.
  - **Pet and demon talents** (Unleashed Fury, Ferocity, Frenzy, Fel Vitality, Demonic Tactics...) roll if you have
    Tame Beast or a demon summon.
  - **General talents** (Anger Management, Vitality, Vigor, Meditation, Divine Aegis, Bladed Armor, Cheat Death,
    Last Resort, Pursuit of Justice...) are now in the general pool for the roles they suit.
  - **Talents that follow another** (Trail of Ruin, Cobra Strikes, Improved Spirit Tap...) roll once you have the
    talent before them.

## 2026-12-08: Firepit Tier II tier sets

- **Five tier sets** now drop in the Firepit, each 8 pieces with 2, 4 and 6-piece bonuses:
  - **Bloodied Contender** (melee, plate): more physical damage, more crit, and melee crits trigger Blood Frenzy
    (15% attack speed for 8 sec).
  - **Unbreaking Guard** (tank, plate): more Stamina, less damage taken, and a dodge, parry or block wards you for 4%
    of your maximum health.
  - **Brilliant Scholar** (caster, cloth): more spell damage, more spell haste, and spell crits trigger Brilliance
    (10% spell damage for 8 sec).
  - **Unyielding Medic** (healer, cloth): more healing, more spell crit, and critical heals heal for 20% more over 6
    sec.
  - **Trained Sniper** (ranged, mail): more ranged attack power, more crit, and ranged crits trigger Steady Aim (15%
    ranged attack speed for 8 sec).
- From wave 45 on, an armor piece from the Firepit has a 1 in 5 chance to be your role's tier set piece instead.
- **Firepit Tier II**: gear earned past wave 105, in the Depths, has a quarter more stats and is tagged "Firepit Tier
  II".

## 2026-12-08: Deep Wounds and Soul Rending fixes

- **Deep Wounds** can now be rolled. Like Trauma, Flurry, Unbridled Wrath and the other talents that trigger off any
  melee swing without naming an ability, it was never offered to anyone. Each now rolls for a Hero who knows an
  ability that strikes with their weapon (Heroic Strike, Mortal Strike, Sinister Strike...).
- **Soul Rending** now heals off all the damage you deal, from any class's abilities: ranged attacks and shots, damage
  over time and bleeds, and the damage of runes and procs. Before, it healed only off melee and direct hits, so it
  mostly worked with Demon Hunter abilities.
- **Soul Rending works in Bear and Cat Form.** Every Demon Hunter and Monk talent was set to need a weapon, and the
  game turns off a weapon talent's effects in a feral form, so they never triggered while shapeshifted. None of them
  need a weapon now.

## 2026-12-08: BONEEEEESTO- Well that was awkward

- A new achievement: **BONEEEEESTO- Well that was awkward**. Defeat Lord Marrowgar in the Firepit Depths within 4
  minutes of the pull.
- It rewards a new flying mount, the **Scorched Frostblood Vanquisher**: a Frostbrood Vanquisher melted down in the
  Firepit, embers still glowing through its bones. Like every mount, the whole account keeps it.

## 2026-12-08: Wave 120, Lord Marrowgar, The Bone Tempest

A new major boss waits at **wave 120** of the Firepit Depths: **Lord Marrowgar, The Bone Tempest**, a 10 minute fight
in five phases.
- **Bones of the Fallen**: Bone Slice cleaves a wedge before him; share it with a second Hero to split the damage.
  Bone Spikes impale Heroes and stay standing as obstacles. Coldflame runs along the floor, stops at the first spike
  it meets and branches off it.
- **Impaled**: you're pinned for 4 seconds alone (6 in a group). Break the spike to free a friend, or press the
  **Break Free** button that appears (at once alone, after 2 seconds in a group; `/efbm free` works in a macro).
- **Bone Storm**: he charges from wall to wall, shattering the spikes in his path. One Hero is **Marked for the
  Storm** and picks which of two pads he charges to. When he hits the wall he is stunned and takes more damage for 6
  seconds.
- **The Graveyard Rises** and **The Last Bone Storm**: spikes erupt in waves, then two previewed routes and a burning
  outer ring with one marked crossing.
- **Nothing Remains**: at 9:40 he ends it. Beat him before then.
- With 4 or more Heroes, **Creeping Death** drains 5% of everyone's health every 3 seconds for the whole fight.
- Defeating him earns **The Bone Tempest** achievement. **Lord of the Firepit** now asks for all seven major
  bosses.
- The Firepit Champion moves to wave 135; the majors then come in turn every 15 waves.

## 2026-12-08: Legends of the Firepit

Seven new achievements for the very best, with new wings, effects and titles:
- **Blink of an Ember**: clear wave 100, Kill Your Hundred, within 60 seconds of its start. Rewards **Phoenix
  Wings** and the title **the Firestorm**.
- **The Undying**: clear waves 1 to 100 in one run alone, without falling once. Rewards **Molten Wings** and the title
  **the Undying**.
- **Sixfold Crown**: defeat six major bosses in one run. Rewards **Ashen Wings**.
- **Two Hundred Waves**: clear wave 200. Rewards the **Wings of the Inferno**, the greatest wings yet, and the title
  **Inferno Incarnate**.
- **Wildfire Run**: clear wave 50 within 20 minutes of starting a run at wave 1. Rewards **Cinderstorm**, a whirlwind
  of fire around you.
- **A Million Fallen**: land the killing blow on 1,000,000 enemies in the Firepit. Rewards the title **the Endless**.
- **Perfect Forge**: defeat the Forgewarden without anyone being hit by a Rune Blast or Overload beam. Rewards
  **Runeforged Glow**, a new weapon glow.

## 2026-12-08: Tank and caster runes hit every enemy

- Every area hit of the **tank and caster runes** now strikes every enemy in reach, no target cap. Tanks hold and
  hurt whole packs, and ranged Heroes keep up with melee on area damage. Stormbound Conduit and Wild Hunt (usable by
  ranged Heroes) are included. Melee and healer runes, chains and bounces are unchanged.
- **Ursoc's Champion** no longer needs Maul. Without Maul, the impact releases when the guard ends.
- With no cap left to raise, two options are new: **Packbreaker** (Ursoc's Champion) makes the impact deal 10% more
  for each enemy it strikes past the first (50% more at most), and **Pack Ravager** (Wild Hunt) makes a beast's tear
  reach 8 yards instead of 5, at 100% of its bite.

## 2026-12-08: Firepit boss reworks

- **The Forgewarden** (wave 90) replaces the Furnace Warden: six runeforges ring the arena. They fire **Rune Blasts**,
  beams straight across the arena at a Hero, and lob **Molten Bolts** that leave burning ground for the rest of the
  fight, so carry them to the edge. At 70% and 35% it **Overloads**: two forges at a time fire beams that cross on a
  Hero. Its Forge Crush hits harder and wider, it brands a Hero, and it has three times a major boss's health.
- **The Cinder Matron** (wave 75) has 2.5 times the health and uses her abilities about twice as often.
- **The Ironbound Colossus** (wave 60) is easier to read: its Flame Vent walls no longer spin (the burning markers and
  the damage could drift apart); they stand still for 15 seconds, and its other area attacks wait while they burn.

## 2026-12-08: Boss adds are a threat

- Every creature a Firepit boss brings now has **10% of the boss's health**: the Ashfleet Captain's deckhands, the
  Colossus's Slag Cores, the Cinder Matron's Web Anchors, Onyxia's whelps, Broodguards, Warders and Brood Commanders,
  and Marrowgar's skeletal soldiers. They no longer fall in one or two hits.

## 2026-12-08: Firepit titles and cosmetics

- **Titles** for Firepit achievements: **Firepit Challenger** (wave 25), **the Unburnt** (wave 50), **of the
  Firepit** (wave 75), **Pitlord** (wave 100), **of the Depths** (wave 150), **Lord of the Arena** (all six major
  bosses), **Onyxia's Bane** (defeat Onyxia) and **the Queen-Slayer** (defeat Onyxia alone).
- New feat **Blazing Vanquisher**: land 100,000 killing blows and deal 1 billion damage in one run. Its title:
  **Blazing Vanquisher**.
- **Weapon glows**, cosmetic only, one at a time: **Emberglow** (wave 90), **Frostfire Glow** (wave 120) and
  **Searing Glow** (100 Firepit bosses).
- **Ember Footprints** (new feat: 100,000 Firepit killing blows): a trail of glowing embers behind you as you
  walk.
- New feat **Flamewreath**: with at least 5 Heroes, clear waves 1 to 130 in one run without anyone falling. It
  earns the **Flamewreath**, a halo of living flame over your head.
- Already earned one of these achievements? You get its reward the next time you log in. The cosmetics are in your
  spellbook's General tab: cast to put on, cast again to take off.

## 2026-12-08: Onyxia's Brood Commanders

- Onyxia's eggs now only hatch one way: a **Brood Commander** walks in from a gate to the fullest nest and channels
  **Call of the Brood** for 60 seconds. You can see it: fire streams from him into an egg, and his cast bar and the
  boss-mod bar count it down. One comes at 0:20, 2:40, the Royal Hatch (5:05) and 7:40, never more than one at a time.
- While he channels, that nest's eggs can be attacked. **Kill him** and the call stops (the eggs seal up again for a
  later commander). **Break every egg** and the call fails. Interrupts, stuns, fears, knockbacks and taunts don't
  work on him.
- If the call finishes, **20 whelps** pour out and come for you, and for **every egg left alive** Onyxia heals 20% of
  her health and deals 20% more damage for the rest of the fight (Brood's Vengeance).
- **Her breath over an egg hatches it on the spot** (4 whelps), and a new egg is laid in its place 3 seconds later.
  Watch where you bait her Double Deep Breath: each pocket's diagonal runs through a nest.
- Her breaths no longer heat nests, Broodguards no longer stoke them (they just fight), and whelps attack you instead
  of running to feed her.

## 2026-12-08: Blazing Champion's Wings

- Clearing the Firepit's wave 105 now earns everyone in the run the **Blazing Champion's Wings**: wings of living
  flame, bigger than the Seraph Wings, with embers rising off them. Find them in your spellbook's General tab.
- Onyxia, Queen of the Firepit, has 10 million health when you face her alone.
- The Firepit Depths are brighter, lit in an icy blue, and their braziers burn with blue fire.

## 2026-12-07: Festering Host fixes

- Army of the Dead's Risen Liches are half the size and stand at the back of the pack.
- Army of the Dead with Festering Host now shows its cooldown on your action bar.
- New option **Restless Legion** replaces Death Pact in the Legion slot: Army of the Dead's cooldown is reduced to 2 min.
  If you had Death Pact picked, you now have Restless Legion.

## 2026-12-07: The Firepit Depths

- Clearing wave 105 now breaks the Firepit. The floor cracks apart, the Ring erupts, and you're thrown up and fall
  into the **Firepit Depths**, the ring far below. Your run goes on down there from wave 106, and everything you've
  earned comes down with you.
- **Tier 2**: every wave in the Depths has twice the health and deals twice the damage.
- Starting from a checkpoint past wave 105 (wave 110 or later) starts your run in the Depths.

## 2026-12-07: Kill Your Hundred (wave 100)

- Wave 100 is no longer the Firepit Champion's. It is **Kill Your Hundred**: a hundred enemies, each with half the
  wave's health, and three of the ladder's bosses. The first boss enters with the wave, the second when a third of
  the Hundred have fallen, the third at two thirds. The field holds half again as many enemies, reinforcements come
  in fast, no Pressure builds, and wave 101 waits until everything is dead. The boss mods add-on counts the Hundred.
- No Marked for Carnage at wave 100. The Firepit Champion now comes at wave 120, after Onyxia at 105.

## 2026-12-07: Onyxia, Queen of the Firepit

- **Wave 105 is a new fight.** Onyxia now runs on a single 10-minute clock with four phases. At 9:40 she starts
  casting **The Firepit Falls**, and at 10:00 everyone still standing dies. Kill her first. The fight is for 1-10
  Heroes and scales with the group's size.
- **Bait her breath.** Several times a fight, one Hero is marked. Stand on a lit pad and her Deep Breath fires down
  that pad's lane 2 seconds after the bait locks. It deals 110% of your health, so get off the line. Miss the bait
  and she picks the target herself, and it's worse.
- **Her nests.** Four nests of eggs sit by the braziers. Breaths down a diagonal and the Onyxian Broodguards' **Stoke
  the Clutch** heat them. Two heat hits start a 6-second hatch. Break the eggs or face the whelps, which run to
  her and feed **Hatchling's Fury** (faster attacks).
- **Her court.**
  - **Broodguards** stoke the nests: interrupt, stun, taunt or pull them away.
  - **Royal Warders** shield the eggs in the Royal Hatch: taunt them or move them out.
  - Her adds now scale with her, so her whelps are no longer paper.
- **Her phases.**
  - Gate baits on the ground.
  - Three flights with Crossfire and a Landing Crush, each followed by 8 seconds where she takes 20% more damage.
  - **The Royal Hatch:** burn one clutch with her own breath and stop the other.
  - **Ring of Cinders:** a burning ring, and a roar if you're still inside it.
  - **Double Deep Breath:** two breaths, then one pale pocket that is the only safe spot from Queen's Roar.
- **Her hits hurt.** Her blows deal their full damage whatever your role. The heavy ones leave **Charred Flesh**:
  12% less healing taken and a burn, stacking four times. **Royal Bite** makes her next two swings at the tank 50%
  harder.
- **The boss mods** show her clock, the marked Hero and their pads, all four nests' states and the Broodguards'
  casts.
- **Fixed:** Underbog Frenzies, Drakkari Frenzies and Proto-Drake Riders in the Firepit could not reach anyone on the
  dry floor. They flew to the middle and evaded every attack. They now walk.
- **Achievements:** Egg Smasher is now "empty three of her nests without a whelp hatching", and Whelp Wrangler needs
  10 whelps.

## 2026-12-07: Windfury Weapon fixed

- **Windfury Weapon now strikes with any melee weapon.** Its extra attacks never fired with a sword, two-handed sword
  or polearm in your main hand, or with any two-hander in your off hand (Titan's Grip). They now work with every
  melee weapon the imbue goes on.
- **Windfury's extra attacks now use your rank's attack power bonus.** They always used the first rank's (46 attack
  power); a level 60 Hero's Windfury Weapon now adds 333.

## 2026-12-07: The Festering Host reworked

- **Ghouls have no limit any more.** Every 2nd hit of your Frost Fever or Blood Plague raises a Festering Ghoul
  beside that enemy, and Scourge Strike on a diseased enemy raises one too. Each stays 15 sec and claws for Shadow
  damage, turning on a new enemy when its own dies.
- **Death Coil and Blood Boil feast.** Each consumes up to 5 Ghouls and deals 25% more damage for every one.
- **Ghoul Frenzy** no longer needs your Raise Dead ghoul: it sends your Ghouls into a frenzy, attacking 150% faster
  for 5 sec.
- **Army of the Dead** is instant and raises 10 Ghouls, 5 Risen Liches and 5 Gargoyles for 30 sec. While it stands,
  Death Coil is a volley of 3 coils, each giving a different disease (Frost Fever, Blood Plague, Rotting Plague).
- **15 new options** in three slots:
  - **Horde**: Swollen Ghouls (40% more damage), Shambling Horde (2 Ghouls from Scourge Strike and Blood Strike),
    Enduring Ghouls (25 sec), Gnawing Ghouls (their attacks extend your diseases), Plagueborn (a Ghoul every tick).
  - **Feast**: Gluttonous Feast (up to 8), Corpse Echo (consumed Ghouls may rise again), Bursting Feast (they burst
    on the pack and spread your diseases), Runic Feast (3 or more give a rune back), Bone Feast (Bone Shield charges).
  - **Legion**: Endless Frenzy (10 sec and 3 Ghouls), Frenzied Feast (40% a Ghoul while frenzied), Grand Army (40 sec,
    Liches and Gargoyles 30% stronger), Ebon Plague (15% more Shadow damage taken after a feast), Death Pact
    (sacrifice a Ghoul instead of your pet).
- Your Festering Host picks are cleared so you can choose again. Update your client to see the new text.

## 2026-12-07: Firepit achievements and realm firsts

- **52 Firepit achievements.** A new category in your achievement window, The Firepit, with three sections:
  - **Waves**: clear wave 5, 10, 15 and on up to 150; clear deep waves alone; clear wave 30 as a pair, 45 as three,
    or 30 with a full ten.
  - **Bosses**: beat each of the six major bosses, all six for Lord of the Firepit, every ladder boss, beat a major
    with 3 minutes to spare or with 10 seconds left, and Onyxia's own: crush three clutches, beat her with no one
    caught in a Deep Breath, or beat her alone.
  - **Feats of the Pit**: clear wave 25 with nobody falling, be brought back three times in a run, clear a wave at
    peak Pressure, earn five pieces of spoils in a run, be the last Hero standing, 50 whelps in a run, big damage,
    healing and toughness runs, and lifetime goals for runs finished, killing blows and bosses beaten.
- **Realm firsts are here.** Seven Feats of Strength, one Hero each: Realm First! Level 60, Firepit waves 50, 100
  and 150, wave 50 alone, Lord of the Firepit, and the first group to beat Onyxia in the Firepit (everyone in it).
- Update your client to see the new achievements in your achievement window.

## 2026-12-07: Onyxia comes to the Firepit

- **Wave 105 is now Onyxia, the Broodmother of the Firepit.** Her lair's fight, brought to the arena and made
  meaner. Her eggs lie in clutches around the edge: step on one and it cracks into a whelp, and every so often a
  clutch starts to hatch: stand on it to crush it (two of you in a group of five or more), or it bursts into whelps.
  On the ground she breathes fire in front, sweeps her tail behind (knocking you away) and buffets everyone near her.
  At 65% she takes to the air: Fireballs rain under you, she flies to the edge and Deep Breaths across the whole
  arena (get to the sides or die), whelps pour in through both gates, and Onyxian Lair Guards join the fight. At 35%
  she lands and the whole brood awakens at once, and her Bellowing Roar sends everyone running as the floor erupts.
  At 10% she loses it entirely. You have 8 minutes. After 105 she comes round again with the other major bosses.
- **Seraph Wings are reshaped again.** Four broad, soft ribbons of light on each side, stacked up the back and
  sweeping up and out like a pair of wings. No more lightning-like strands or sparks. Update your client to see them.
- **Seraph Wings are in the General tab** of your spellbook now, not the Demon Hunter's. Update your client.

## 2026-12-07: Targeted talent rerolls, Guardian Flare

- **Targeted rerolls now work on talents too.** Select one of your talents and press Targeted (or pick Targeted... in
  a talent's reroll popup), choose the talent you want from the list with its chances, and set the most Eyes to spend.
  The talent is rerolled again and again, an Eye a try, until the one you picked comes or the Eyes run out. Only the
  last roll is shown, and a chat line tells you how it went. Talents you already have can't be picked.
- **Guardian Flare** (Seraphic Form) now buffs every ally Seraphic Flare heals, not just its target: each takes 40%
  more of your healing for 10 sec.
- **Seraph Wings have new textures.** The tendrils now carry wispy strands of light, their glow is veined with
  flowing energy, and the light rays behind your back are smoky beams. Update your client to see them.
- **Seraph Wings now show up in game.** The animated wings didn't appear at all; update your client.
- **Seraph Wings are reshaped.** Each wing is now five thick streamers of light, bunched together on the lower back
  and trailing out side by side and gently up, the tips staying below the head. Fewer sparks, and the light no longer
  jumps each time its flow loops.
- **Soul Rending can now be rolled.** It waited for an ability no Demon Hunter has; it now comes to Heroes who know
  Fel Metamorphosis or Chaos Strike.
- **Touched by the Light can now be rolled.** Only Heroes who knew Hammer of Justice could get it; it now comes to
  Tanks and melee fighters (it turns Strength into spell power) and Healers.
- **Seraph Wings are now learned.** Using Seraph Wings (or its violet or crimson kind) teaches a spell in your
  spellbook's General tab: cast it to put the wings on, cast it again to fold them away. Wearing one pair takes off the
  others. Wings you had as a cloak arrive in your mailbox as the new item.
- **Seraph Wings flow.** The streamers bend along their whole length, ripple outward in waves, and sway back
  away from your back and in again.

## 2026-12-07: Seraph Wings come alive

- **Seraph Wings are now animated.** The wings slowly lift and settle as if breathing, every tendril ripples like it is
  caught in a breeze, comets of light race out along them, two fans of light rays turn slowly behind your back, and
  sparks drift down off the wings and fade. Update your client to see it.

## 2026-12-07: Seraph Wings

- **A new cosmetic cloak: Seraph Wings.** Wear it and wings of flowing light unfurl from your back: fans of glowing
  tendrils, white at the heart and sky blue at the edge, with the light streaming out along them. The cloak has no
  stats; it is worn for its look. Untick Show Cloak in the Interface options to show only the wings. GMs hand it out
  for now. Update your client to see them.

## 2026-12-07: Fireforged gear for everyone

- **Any player can now type `.firepit gear <mix>`** to get a whole Fireforged set for themselves, no GM needed. Pick a
  stat mix: `caster`, `healer`, `melee`, `tank`, `elder`, `eagle`, `monkey`, `hunt` or `bear`. Add an item level
  (12-120, 120 if left out), `titan` for Titanforged pieces, and `affixed` to give every piece a bonus effect and a
  minor effect, like an Epic Firepit drop (rolled for the mix's role). For example
  `.firepit gear healer 100 titan affixed`. You get armor, cloak, neck, two rings, two trinkets and weapons.

## 2026-12-07: A test raid: Lord Marrowgar, supercharged

- **GMs can now take their whole group into a raid test.** `.fpraid` takes the GM's party or raid (up to 40, any
  level) straight into Lord Marrowgar's room in Icecrown Citadel, scaled to the group's level. Only Marrowgar is there.
- **A ready check first.** Everyone gets a Ready / Not Ready popup, just like queuing the Firepit as a group, and has
  40 seconds to answer. Once everyone is ready, the whole group goes in together, wherever they are: anyone dead is
  brought back, and anyone in combat, on a flight or in another instance comes along. If anyone says not ready, or time
  runs out, nobody goes. Players who are offline, in a battleground or already teleporting aren't asked, and the GM is
  told who. A GM on their own goes straight in.
- **Built to be brutal:** 150 million health for a group of 10, more for bigger groups (337.5 million for 25), and
  melee swings of about 5,000 before armor.
- **His fight is the one you know, with everything turned up:**
  - Bone Spikes come twice as often, even during Bone Storm.
  - **Coldflame Nova**: when his bones blaze, eight lines of Coldflame burst out from him.
  - **Storm Surge**: Bone Storm leaves extra Coldflame crosses wherever he goes.
  - **Bone Shrapnel**: red circles appear under three of you. Get out within 3 seconds.
  - **Splintering Spikes**: a Bone Spike you break bursts 3 seconds later. Step away.
  - **Splintered Fury**: at 75%, 50% and 25% health he hits harder and shakes the room. Get into the green circle
    around him within 4 seconds, then dodge the Coldflame that follows.
  - **Death Throes**: under 20%, Bone Shrapnel comes twice as often, on five of you.
- **And nine new mechanics.** Some lock you down:
  - **Bone Prison**: two of you are frozen in ice. Break them out within 10 seconds, or the prison shatters and hits
    everyone hard, the one inside hardest.
  - **Marrow Shackles**: a red circle appears around him. Get out fast: 1.5 seconds later everyone is rooted, and then
    it blasts. His tank is spared.
  - **Grip of the Ossuary**: he pulls everyone onto him, then spins a short Bone Storm. Run.
- **The others:**
  - **Bone Chains**: you're chained to another Hero for 15 seconds. Stay within 12 yards of them or you both bleed.
  - **Ossuary Collapse**: the room shakes, hurting everyone and leaving **Brittle Bones**, which makes you take 10%
    more damage per stack. The stacks never go away, so a long fight gets deadly.
  - **Closing Grave**: a green circle around the middle of the room shrinks. Stay inside it.
  - **Femur Sweep**: for 10 seconds, turning lines of Coldflame sweep out from him.
  - **Soul Splinter**: two purple circles. Get three or more of you into each, or it bursts on everyone.
  - **Bonelord Ascendant**: at half health two Ancient Skeletal Soldiers join him, the grave never fully opens again,
    and Grip comes more often.
- **Every mechanic is marked on the floor**, like the Firepit's: circles in red (get out), green (get in) and purple
  (share it) whose timers fill to the edge as they land. Coldflame is shown as red lines before it runs, Bone Prisons
  have a frost circle that fills as the shatter comes, and chained Heroes have a mark under them that turns red when
  they're too far apart.
- **New add-on: Emberforge Boss Mods.** Timer bars count down to each mechanic, Bone Storm and Berserk, and turn red
  in the last 5 seconds. A warning flashes on screen as each one hits. Type `/efbm move` to drag the bars, and
  `/efbm test` to see them.
- **It's a test.** Nothing drops. A minute after he dies or you wipe, everyone is sent back where they started, alive.

## 2026-12-07: The Firepit fights the whole party

- **In groups of three or more, the enemies go after everyone, not just the tank.** Each has its own timer:
  - **Rending Wound** (from wave 1): melee enemies make Heroes near them bleed. It stacks up to 3 times and can't be
    dispelled.
  - **Ground Slam** (from wave 1): a melee enemy next to two or more of you marks the ground around itself. Get out
    within 2.5 seconds.
  - **Searing Hex** (from wave 5): casters set a few of you burning for 12 seconds. It's Magic, so dispel it.
  - **Mortal Wound** (from wave 10): the target of a melee enemy, usually the tank, takes 40% less healing for 8
    seconds.
  - **Flame Wave** (from wave 10): a caster spends 2.5 seconds gathering fire that burns the whole party. Interrupt
    or stun it.
  - **Curse of Ash** (from wave 15): a few of you deal 20% less damage for 15 seconds. It's a Curse.

  Their damage grows with the waves. Solo and duo runs are unchanged.
- **No more free refills.** Clearing a wave no longer restores your health and mana; what a wave takes stays taken.
  A cleared boss wave still raises the fallen.
- **Boss waves come on time.** The boss no longer waits for the field to be cleared: when the wave's timer runs out,
  the boss enters, and whatever is still alive fights beside it. You get a 20-second warning before it arrives. The
  timer only stops while a boss is alive.
- **Affix attacks can overlap.** Two arena dangers can now land at the same moment (a third still waits). Keep
  moving.

## 2026-12-07: The Classless window on one screen

- **Everything at once.** Your abilities, your talents and the Codex now sit side by side: no more pages to click
  between. Abilities are two to a line (by class or A-Z), talents one per line with their rank and tree.
- **Specializations are tabs** across the top: click one to switch, with Rename and Protect at the end and **+** for
  the empty ones and the ones to buy.
- **Click to select.** Click any of yours (several for several) and a bar appears along the bottom: Reroll them all,
  a Targeted reroll on one ability, Protect, or Clear. Escape clears the selection before it closes the window.
  Selecting one opens its class in the Codex, and a talent opens its tree.
- **The Codex is the right-hand column**: the twelve classes as icons, then Abilities (with the Known, Learnable and
  Later filters) or Talents (a tab per tree). One search filters all three columns.
- The die and the shield still show on each row when you hover it.

## 2026-12-07: A new Classless window, with multi and targeted rerolls

- **The Classless window (N) is rebuilt.** A rail on the left opens **My Build** (your abilities grouped by the
  class they come from, your talents and your active specialization), **Specializations** (a card each) and the
  **Codex** (any class: its abilities marked Known, Learnable or Later, and its talent trees, or all of them side by
  side). Your role, active specialization, Eyes of Unlearning and talents sit as chips along the top, beside one
  search for everything.
- **No more right-clicking.** Every ability and talent of yours has a die to reroll it and a shield to protect it
  ("Locked" is now "Protected"). Specializations have Activate, Rename and Protect buttons.
- **Reroll several at once.** Select on My Build, pick abilities and talents, and reroll them all for an Eye each,
  with one confirmation.
- **Targeted reroll.** Search for the ability you want and pick one of yours to replace: it's rerolled again and
  again, an Eye each time, until that ability comes or the Eyes you allowed run out. The window shows the chance per
  try first.
- **Options moved behind the gear:** Hide protected, Instant rolls, and the roll odds panel (now off until you turn
  it on). Escape closes a menu first, then the window. The window remembers its size and where you put it.
- **With ElvUI, the window takes ElvUI's look.** The gear switches it back.

## 2026-12-07: Healers toned down

- **The Healer role no longer gives 60% spell haste.** Your heals cast at their normal speed.
- **Healing spells and healer runes heal 40% less**, whatever your role: the healer's abilities (Chain Heal,
  Flash Heal, Renew, Prayer of Mending and the rest) and every heal of a healer's Legendary Rune (Guiding Light,
  the Seraphic Form, the Sanctified Paragon and the rest). A tank's or a damage dealer's own healing, like Death
  Strike, leech or potions, is not cut. Shields are unchanged.

## 2026-12-06: Firepit: Molten Eruption can't overlap or land while you're stunned

- **Molten Eruption hits a Hero once per volley.** Its rings land under up to 3 Heroes; Heroes standing together
  could be hit by two or three rings at once, each worth most of their health. Now a Hero takes one ring per volley
  at most.
- **A danger on the floor can't hit a Hero who couldn't move.** A Hero stunned, feared or confused when a Firepit
  ground danger goes off (or up to a second before) is spared it, so a boss's stun, like Lord Roccor's, can no
  longer pin you in the fire. Soaks (the Forge Hammer) still count you.

## 2026-12-06: Rune tracker fixes

- **Duelist: the Pistol Shot tracker is full when Opening Shot is ready.** It used to drop to empty the moment your
  free Pistol Shot readied; it now stays full until you spend it.
- **Fel Barrage: the tracker counts all your Fel Glaives.** It showed only the glaives over your current target;
  it now counts every glaive you have hanging, which is what Eye Beam overcharges.
- **Trackers for an option you haven't picked are hidden.** Sanctified Paragon's Condemnation, Stormreaver's Tempo
  and Thornstorm's Nature's Fury bars now show only when you've picked the option that builds them, instead of
  sitting empty.
- The leftover tracker for the retired Unbroken Onslaught rune is gone.
- **Fixed: an error when hovering or renaming Specialization V and up.** The tooltip and the rename window now
  name every specialization up to XIV.

## 2026-12-05: Rune abilities stay on your bars when you swap specializations

- **Fixed: a rune's own abilities fell off your action bars when you swapped specializations.** Abilities a
  Legendary Rune puts in another's place (Recall Glaive, Trueshot, Pistol Shot, Crimson Communion and the rest) now
  come back to the same buttons when you swap back, as your other abilities do. A button whose ability you no longer
  have is left empty instead of keeping the other specialization's.

## 2026-12-05: Rune fixes and minimap buttons

- **Minimap buttons for the Combat Log and the Rune Trackers.** Two new round buttons sit on the minimap's edge
  beside the other Emberforge buttons. The Log button opens the log window (right-click starts or stops logging; a
  red dot shows while it logs), and the Trackers button opens the tracker editor. Drag either one around the
  minimap to move it.
- **Silver Aegis: a big ward is no longer cut down.** A Silver Ward larger than the usual cap now keeps its full
  size instead of being trimmed to the cap.
- **Duelist: Loaded Powder reworked.** A Fire Blast hit now loads 2 powder explosions instead of 1 and they wait
  16 sec instead of 8, so each of your next 2 Pistol Shots explodes. Flame Pistol and Loaded Powder now work
  together: with Flame Pistol, each loaded explosion is the bigger Flame Pistol blast that hits up to 5 enemies.
- **Magma Heart: Overcharge and Fulgurite add up.** A Lava Burst crit with both now gives the Magma of each.
- **Buff timers match the rune.** Sunshard, Sunlight and Moonlight, Northwind, Northern Endurance, Frozen Prey,
  Hungering Rift and both Ember Rush buffs showed the wrong time left on their icons; they now show the real one.
- **Red Communion's Blood Boil is now Crimson Communion**, so it no longer shares its name with the plain spell.

## 2026-12-05: Rune descriptions a new player can follow

- **Every Legendary Rune's words are rewritten.** Each rune's description, its 15 options, its builds and its in-game
  tooltip now say plainly what sets each effect off, what it does, how much (and of what: your spell power, your
  attack power, that spell's damage), how long, how far and how often. Every rune word (Thunder, Whispers, Toxin,
  Beats, Fervor and the rest) is explained the first time it comes up. Every number was checked against what the
  rune really does, and where the old words were wrong, they now say what happens.
- **Heals and shields show what lands.** Some runes listed their heals and shields at a third of their real size
  (Seraphic Form, Sanctified Paragon, Wellspring, Ursoc's Champion and others); they now show the full amount.
- **The Splintered Crown sits around your back.** Its Icicles now hover in a loose half circle behind your
  shoulders, aimed where you look, instead of in an arc over your head.
- **Fixed: the Crown Volley's Icicles showed as checkered cubes.** They fly and shatter as Icicles again.

## 2026-12-05: The Crown Volley hits hard

- **The Crown Volley is now the Splintered Crown's payoff.** Each of its 15 Icicles deals **30% of your power**
  (was 10%; Avalanche 45%, was 16%), about half the rune's damage in most builds. To pay for it, the rune's other
  damage is a little lower (about a fifth) and Shatterpoint's bonus is 30% (was 75%). The rune's best builds stay
  about as strong as before.
- **The crown works for melee Heroes.** Its Icicles use your Frost spell power, or **half your attack power** if
  that is higher (as the Spellblade does), so a melee Hero's Icicles no longer hit for a few dozen.
- **The crown looks gathered, not set out.** Its Icicles sit a little unevenly, each its own size, angle and spin, and
  each volley Icicle flies from its own place in the crown instead of all from one point.

## 2026-12-05: Spellblade's bound school

- **Your Bound Spell now powers its whole school.** While the Spellblade is bound, your other spells and abilities
  of the Bound Spell's school deal **25% more**: bind Frostbolt and Frost Strike, Howling Blast and Frost Fever hit
  harder; bind Fireball and Flame Shock does. Direct hits, weapon strikes and damage over time all count. The Bound
  Spell itself and the blade's Spellstrikes and Unleashed burst are not raised (the stacks already raise them).

## 2026-12-05: Splintered Crown rework and fuller rune descriptions

- **The Splintered Crown now builds to a Crown Volley.** Frostbolt still forms Icicles (40% of its damage, 1 sec
  later) and Ice Lance still looses 2. Every Icicle that strikes now adds a **Splinter** to your crown, and you can
  see them: small Icicles gather in an arc above your head, one per Splinter, aimed where you look and spinning.
  At **15 Splinters**, your next Ice Lance unleashes the **Crown Volley**: the whole arc flies at once, 15 Icicles
  split among the target and every enemy within 10 yards (a lone target takes them all). The Icicles tracker now
  counts Splinters (0 to 15) instead of Icicles waiting, which never got past 2.
- **New slots and 15 new options:** Formation (what forms more Icicles: Howling Blast, Icy Touch, Frost Shock,
  Blizzard, Cone of Cold), Winter (how your Icicles strike: Glacial Spear, Splintering Ice, Permafrost, Deepening
  Frostbite, Brittle) and Arctic Force (how the crown is unleashed: Avalanche, Shatterpoint, Frozen Field, Refreeze,
  Cold Front). Cone of Cold and Blizzard no longer loose Icicles on their own: take their Formation option.
  **Your Splintered Crown picks were cleared**: choose again.
- **Rune descriptions can run longer.** The rune page's description now has room for up to three lines, and the
  medallion, slots and options move down to make space. The Splintered Crown's description and options are the
  first to use it.
- **Smaller client updates.** The client patch is now split into three archives by how often each part changes:
  `patch-enUS-4.MPQ` (game data, icons and UI, about 9 MB), `Data\patch-5.MPQ` (spell effects and sounds) and
  `Data\patch-6.MPQ` (creature, item and login scene models). Most updates now only change the 9 MB archive instead of
  an 82 MB one. The launcher installs the two new files on its own.
- Fixed: the Icicles' missile and the Echoing Thunder field, and the Phoenix and Satellite Orb looks and two Grave
  grounds, shared effect slots, so one of each pair could show the wrong model.
- Update your client patch.

## 2026-12-05: Rune Trackers window fixes

- **The selected tracker in the list showed as an empty purple box.** Its icon, name and value now show on it.
- **Nothing spills out of the window anymore.** The window is taller, so Spark and Smooth fill, the text Size
  slider (which could not be reached before) and Add marker sit inside their tabs; the Height box, the text
  tokens, the marker hint and the last tab fit in the width; Scale and Spacing no longer overlap.
- **The preview** shows whole stacks for trackers that count (no more "11.7 / 15"), and its spark no longer draws
  over the bar's text.
- Add marker now sits under your last marker and hides at five.

## 2026-12-04: Cleanup of retired rune data

- **The Bind Spell School window shows one Bound Spell.** The leftover main-hand and off-hand slots from Twin Bind
  are gone. Update your client patch: an older patch can no longer bind a spell.
- **Retired spells removed:** spells left over from older rune designs that nothing used anymore (Twin Bind's 15
  fused Unleashed spells, and a few auras and strikes from earlier designs of the Stormbound Conduit, Shattered
  Sun, Ursoc's Champion and Whitefang). Nothing you play changes.

## 2026-12-04: Loot follows your role and your weapons

- **Ranged casters got Strength and Agility gear from the Firepit.** Firepit loot chose caster or hunter gear by
  your current stats, so a Hero who changed to a ranged caster role while still in melee gear got hunter pieces
  (Agility, mail). Loot now goes by the abilities you know for your role: Intellect gear for a caster, Agility for
  a hunter at range, Strength or Agility for a fighter by its abilities' classes. Green Equip effects follow the
  same choice. The Emberforge Cache does too, and a hunter at range now gets Agility gear and a weapon from it
  instead of caster gear.
- **Tanks keep their weapon setup.** The Emberforge Cache gave every tank a one-hander and a shield. Now it follows
  what you hold: a shield stays a shield, two weapons stay two weapons (a Demon Hunter's), a two-hander stays a
  two-hander. With an empty off hand, a tank who can dual wield may get either a shield or a weapon.
- **Titan's Grip:** the Firepit and the Cache now give a second two-hander for the off hand.

## 2026-12-04: Gear stats from green Equip lines now add up

- **The green Equip: stat lines on Firepit, Emberforge Cache and Fireforged gear only counted once per effect.**
  Five pieces with "+41 haste rating" gave 41, not 205, and taking off one piece could remove the stat even though
  the others still had it. Every piece now counts. Affected: haste, critical strike, hit and other ratings, spell
  power and attack power lines (Swift Hands, Swift Casting, Quickening, Keen Blades, Arcane Power, Veteran's Edge
  and the rest). Percentage effects (such as Focused Strikes) still do not stack with themselves, as their tooltips
  say: the highest one counts.

## 2026-12-04: Spellblade: Steelcaster and Spellweaver

- **Two new Spellblade options in the Spell slot**, a choice of what your Bound Spell scales with:
  - **Steelcaster:** a Bound Spell that spends stacks deals 100% of your attack power more. For melee Heroes with
    little spell power.
  - **Spellweaver:** a Bound Spell that spends stacks deals damage as if your spell power were 75% higher. For
    Heroes rich in spell power.
  - Both grow with the spell's own multipliers (Unleashed doubles them).
- They replace **Overdraw** and **Twin Bind**. If you had picked one of those, you now have Steelcaster (for
  Overdraw) or Spellweaver (for Twin Bind); pick again if you like. An off-hand spell bound with Twin Bind is no
  longer used.
- The suggested build The Fusion is now **The Spellsword** (Tempered Store, Spellweaver, Elemental Rhythm); The
  Weaver takes Steelcaster.

## 2026-12-04: Mixed-level dungeon fix, stronger Bound Spells

- **Rune effects that take a share of a hit were scaled twice in mixed-level groups.** In a dungeon or the Firepit
  with a lower-level member, a higher-level Hero's damage is matched to the group's level. Effects built from a hit
  you dealt were matched once on the hit and again on themselves, so they came out 15-20 times too small (a level
  60 with a level 10 in the group). They are now matched once: among them Splintered Crown's Icicles, Spell Sigil's
  bursts and Spellblade Images, Phoenix Wake's Ember, Arcane Mind's orb, the Owl's Starfire and Wrath strikes,
  Stormbound Conduit, Iron Reckoning, Nightmantle's clones, the Exorcist, the Deathcaller, Duelist, Thousand Whispers,
  and the Demon Hunter and Monk talents that strike or heal for a share of a hit (Chaos Cleave, Bloodlet, Trail of
  Ruin, Soul Rending, Frailty, Thunderfist, Storm, Earth and Fire). The Deathcaller's flat bonus damage was the
  reverse (never matched) and is now matched too.
- **Spellblade: Bound Spells hit harder.** A Bound Spell that spends Spellbound stacks (not Unleashed) now deals 35%
  of your blade power more for each stack it spends, so a melee Hero's spell is worth the stacks it costs (an
  instant Frostbolt from 5 stacks: 175% of your blade power on top of its own damage).
- The Spellbound buff's tooltip said the Bound Spell deals 50% more at 10 stacks; it is your Spellstrikes.

## 2026-12-04: The Spellblade Reforged

- **The Rune of the Spellblade is rebuilt.** It only ever cared about Fire Blast, Arcane Explosion and Frost Nova,
  and spent its Charges the moment you cast. Now your blade stores casting time. Spellblade Heroes choose their three
  options again (the old ones are gone). Client patch and add-ons: update them.
  - **Bind Spell School** (General tab, 30 sec cooldown): bind one of your damage spells, of any school (Fire, Frost,
    Arcane, Nature, Shadow, Holy). It is your Bound Spell, and your weapons glow with its school (brighter as your
    stacks grow). The bind stays through death and relog. `/spellblade` opens the list.
  - **Spellstrike:** every melee hit that lands deals a Spellstrike of that school, 42% of your blade power (that
    school's spell power, or half your attack power if higher).
  - **Spellbound stacks:** each melee ability that lands adds one, up to 15, for 20 sec. Each stores 0.5 sec of
    casting (0.75 sec at 10 or more): the Bound Spell's cast is cut by what is stored and spends what it used
    (Frostbolt: 5 for an instant cast). An instant or channeled Bound Spell spends 2 for 40% more damage.
  - **At 5, Attuned:** Spellstrikes gain their school's effect (Fire burns, Frost slows, Arcane criticals add a
    stack, Nature arcs, Shadow and Holy heal). **At 10, Spellsteel:** Spellstrikes deal 50% more. **At 15,
    Unleashed:** the next Bound Spell is instant and free, deals double, and bursts off your weapons for 250% of your
    blade power.
  - **Spell Sigil** replaces Sigil of Chains: a blue and purple sigil whose pulled enemies are Sigil-bound for
    10 sec; every Bound Spell that spends stacks also strikes each of them. Frost Nova and Death Grip bind for 6 sec.
  - **Spellcatch:** an interrupt that stops a cast gives 5 stacks. **Spellstorm:** Whirlwind, Blade Dance and Divine
    Storm's Spellstrikes deal 50% more, and a spin on 3 or more enemies adds 2 stacks. **Spellblade Images:** your
    Mirror Images cast your spent Bound Spells again at 25%.
  - **New options.** Steel: Critical Edge, Flurry, Blinkstep, Tempered Store, Lingering Charge. Spell: Overdraw,
    Spell Echo, Rebind, Spellcleave, Twin Bind (two spells, one a weapon; Unleashed fires both as one fused school,
    such as Frostfire or Twilight). Bond: Battle Tempo, Spellsurge, Elemental Rhythm, Warding Steel, Siphoning Edge.
  - The rune tracker shows your stacks (marks at 5 and 10) and the stacks your next instant cast needs.

## 2026-12-04: The Firepit Eases Off

- **Fixed: the game could crash when a Firepit or Smoldering Cache item was linked in chat.** The item's extra
  effects travelled inside the link in a way that the game's item comparison (the side-by-side tooltip against your
  own gear) could not read, so hovering such a link crashed the game, and with ElvUI's chat link hover the link only
  had to pass under your mouse. Links are now left untouched, and the Firepit add-on asks the server for the
  linked piece's effects instead. Linked pieces still show their effects.

- **Soul Reliquary: souls circle you.** Soul Fragments now show as pale violet souls circling you, in place of the
  dark Dispersion cloud that swallowed your Hero.
- **Play from the launcher: another crash fix (testing).** The game could still crash right after Play logged you in.
  The automatic login now waits a second and a half for the login screen to settle, then logs in exactly as if you
  had typed your password and pressed Enter.
- **Fourteen specializations.** Silas Darkmoon now sells ten more loadouts, Specializations V to XIV. Each one costs
  25,000 Emberspark more than the one before it: III is 25,000, IV 50,000, V 75,000, and so on up to 300,000 for XIV.
  Each one has its own abilities, talents, runes, action bars and slotted cards. The Darkmoon window's list scrolls
  with the mouse wheel, and the Classless window's Specs tab lists them all.
- **Solo Firepit damage by role.** In a Firepit run on your own, enemies now hit you by your role: Healers take their
  full damage, Tanks 25% less, and Melee and Ranged Heroes 75% less. Boss mechanics and affixes count too, and your pet
  takes what you take. Enemy health is unchanged. Damage dealers going it alone could hardly get past wave 10; now any
  role can push. Groups take full damage whatever their role (at first, groups got the cut too, and their damage
  dealers took almost nothing).
- **Roll odds: talents too.** On the Classless window's Talents tab, the Roll odds panel now lists every talent
  your next talent roll can give, with its exact chance and weight: whether it improves an ability you know, is its
  class's or suits your role, and the Healer's and bear tank's shares. The Spells tab shows abilities as before.
  Add-ons: update them.
- **Restored between waves.** Clear a Firepit wave and everyone standing is brought back to full health and mana.
  Without a heal of your own you used to wear down a little every wave until you fell, often by wave 3.
- **Void Elf cloaks fixed.** Cloaks on Void Elves showed patches of skin, armor and face instead of the cloak, then
  a fan of stretched wedges. They now wear the cloak's own texture over a cape shaped as finely as Blizzard's.
- **Void Elf tentacle glow toned down.** The ponytail tentacle's flowing glow burned near white; it is now a soft
  glow. Client: update it.

## 2026-12-03: The Emberforge Log

- **Roll odds (testing).** Next to the Classless window (N), a new panel lists every ability your next Wildcard
  ability roll can give you, likeliest first, with its exact chance and weight. Hover one to see how its weight is
  made (your role, what you already know, its school and resource). It is there to help us tune the rolls: if
  something looks wrong for your role, screenshot it and tell us. "Hide odds" at the window's top left hides it.
  Add-ons: update them.
- **Emberforge add-ons stay on.** The game needs its Emberforge add-ons, and they could switch themselves off. Now
  they are turned back on every time you reach the character list and when you enter the world, their boxes in the
  AddOns list are greyed out ("Required by Emberforge"), and Disable All or an add-on manager skips them. If one was
  off when you log in, it is turned on and your interface reloads once. Update the game through the launcher.
- **Combat logs.** Type `/emberforge_log` to open the log window and press **Start logging** (or just type
  `/eflog` to turn it on and off). It stays on across logins, and a small "Logging" marker under the minimap shows it;
  click it to open the window. Your group and everyone in your instance are recorded with you. Then open **Account,
  Combat Logs** on the website: every Firepit wave and boss, dungeon boss and fight, with damage done, healing, damage
  taken, buff and debuff uptime, cooldown use, casts and death recaps, graphs and per-ability breakdowns. Logs are
  private; Share makes a link anyone can open. Your newest 25 logs are kept for 60 days. Add-ons: update them.
- **The log window.** See what is being recorded (fights, time, Heroes, size), name the log, **Save log now** to close
  it and start a fresh one, and choose where logging records: everywhere, only in dungeons, raids and the Firepit, or
  only in the Firepit. Your newest logs are listed there; click one to rename it. You can rename or delete logs on the
  website too.

## 2026-12-02: The Firepit Crowds In

- **Choose your role.** A Hero with no role is now asked for one as soon as they log in: a window shows Melee,
  Ranged, Healer and Tank side by side, each with its stat priority, what it rolls, the armor it wears, what it
  holds and its role effect. Pick one there, or later in the Classless window (N); hovering the roles there shows the
  same breakdown. Add-ons: update them.
- **Rune modifiers follow your abilities.** A modifier that buffs an ability now needs you to have it, and one
  whose ability a reroll takes away goes quiet (the rune panel says "Needs ...") until you have it again: no
  more Riptide Spring without Healing Wave or Arterial Echo without Blood Strike. Now checked too: Fatal Opening,
  Unstable Orb, Parting Howl, Clawing Cold, Blackout Combo, Fulgurite, Quick Shades, Unseen Blade, Executioner's
  Shade, Rending Communion, Earthbound Blood, and Resonant Strikes (Lava Lash, not Stormstrike).
- **A friendlier tracker editor.** `/runebars` now opens a WeakAuras-style window: your trackers in a list on
  the left with their live values, the one you pick on the right with a live preview and tabs for Display, Text,
  Markers, Conditions and Load. A modern dark look: rounded boxes, a purple accent, switches, filled sliders that
  take typed values, and dropdowns. The list has a search box, and each rune's group folds away. The preview fills
  and drains to show the look. Tokens are one click, and scale and spacing are in the toolbar. Add-ons: update them.
- **Trackers for the tank runes.** Red Communion shows your Crimson Links and Sanguine Recall's return; the Primal
  Worldwarden the command Stormstrike will echo, the enemies Frost holds and how long the Worldheart stays anchored;
  the Black Covenant Dark Intercession's return and Hollowed on your target. Add-ons: update them.
- **Void Elf tentacles look right.** The ponytail tentacle was painted with pieces of the face and earrings smeared
  along it. It now has retail's own colours: dark to violet, with its glowing swirl flowing down it. Client patch
  (`patch-4.MPQ`): update it.
- **Transmogrification.** Change how your gear looks while keeping its stats: talk to the Transmogrifier beside the
  Keeper of the Ember in Stormwind or Orgrimmar, or type `.transmog portable` anywhere. Every look you loot, buy or
  wear is collected for your whole account. Any armor can take any armor's look, and class-only items are fine.
  Void Elves pay half (Ethereal Connection is here).
- **Mounts are account-wide.** A mount one of your characters learns is known by all of them from their next login,
  and mounts you already have on different characters come together the first time each logs in. You still need
  the riding skill to ride them.
- **A gift for our founders.** Every account made before release finds Reins of the Swift Phantom Stalker in the
  mailbox of the first character to log in. Learn it once and every character on the account has it.
- **Rune trackers.** Your Legendary Runes' build-ups now show as bars: Rot, Whispers, Toxin, charges, fills, a
  window's time left, the Orb's return and more. Type `/runes bars` to style each one like a WeakAura: texture,
  colours, size, break lines, markers, texts, font, when it shows, or **Display as buff** to show it as an icon by
  your buffs. Fits the default UI or ElvUI, and lists the bar textures and fonts your other add-ons share. Copy a
  style with a share string. Add-ons: update them.
- **No crash when Play logs you in.** The automatic login started while the game was still finishing its start-up
  file check, which could crash the game as it opened. It now waits a moment for the check to finish. Client patch:
  update it.
- **Play logs you in for real now.** Signed in to the launcher, Play took you to the login screen with your name
  filled in instead of logging in: the game's file check on start-up came first, and the login waited for nothing.
  It now goes straight to Character Selection. Client patch: update it. An email that was approved cannot apply
  again (the form says so and sends the account link again while it still works).
- **Sign up to join.** "Sign up" on the website and the launcher's sign-in screen asks for your email and a few
  questions. The team reviews it; if you are approved, you get an email with your own link to make the account (it
  only works with your email), and if not, an email saying why. Profile pictures are for staff only, for safety;
  staff frame theirs by dragging and zooming.
- **Your own account.** Accounts are now made from invite links (each makes one): pick your account name, a display
  name, your email and password on the website. The account name is permanent; the display name (shown on the
  forums and website) can change any time, on the website's account page or the launcher's.
  Forgot your password? Ask for a reset email. Sign in to the launcher and **Play logs you into the game by
  itself**. The old Test accounts keep working. Client patch: update it.
- **The Plaguefield has a rhythm.** Enemies in the field now gather **Rot**, shown as a stack count on them: 2
  stacks a second with both your diseases, up to 10 (ripe). The rot's damage grows with the stacks. Blood Boil
  (Heart Strike for one or two enemies) erupts it for 5% of your attack power a stack, 30% more when ripe, and the
  Rot starts over. So: Death and Decay, let it ripen for 5 sec, erupt, repeat. Spamming Blood Boil erupts almost
  nothing. Death's Eruption and Plague Reaper erupt without spending the Rot. Client patch: update it.
- **The Festering Host no longer eats your runes.** It took Icy Touch, Plague Strike and three Scourge Strikes
  to set up one burst, which left nothing for your other Death Knight runes. Now every 3rd tick of your Frost
  Fever or Blood Plague raises a Husk on the enemy it ticks on (once every 4 sec at most). Scourge Strike still
  raises one too. A Death Coil that bursts 3 or more Husks gives back the rune closest to ready. Client patch:
  update it.
- **Healer rune fixes from playtesting.**
  - *Guiding Light*: the Star arrives with one pulse instead of two. Rune tooltips now show shields at their real
    size; the rune power bonus was missing, so Parting Grace's shield looked a third of what it absorbs. Sheltering
    Light now shields 50% of the landed heal, crits included; the rune's power used to be taken off twice. Tidal Farewell
    and Renewed Farewell now heal the bearer for 2.5 pulses and fully renew your Riptide or Renew on them (or place
    it).
  - *Seraphic Form*: Mending Feathers gives a Radiance on every Prayer of Mending heal, including the first.
  - *Sanctified Paragon*: Merciful Ground and Healing Light now heal every injured party member in the aura each
    second, not just one.
  - *Dawnbound Crusader*: Judgment, Crusader Strike or Holy Shock on an enemy marks it (the Dawn Mark debuff), and
    each of them sends an echo. Dawn Vow sits in the Paladin's spellbook tab. Steadfast's afterimage now shows and
    is left for the next echo instead of being used up by the Holy Shock that made it. With no one else hurt,
    Sunburst, Chain of Grace and Shared Pilgrimage heal the most injured ally again instead of nothing. Renewed Oath
    works on every echo.
  - *Wellspring*: Chain Heal on the bearer no longer eats your Riptide. With no one else near, the release flows onto
    the bearer. The Wellspring's count shows how full it is, in percent. Riptide Spring now comes from Healing Wave
    on the bearer.
  - *Thousand Whispers*: Devouring Madness no longer moves your Devouring Plague around. Devouring Plague can
    only be on one enemy at a time, so the Tide moved it from enemy to enemy (and the 20% went with it). The Tide
    now infects those without your Devouring Plague with **Devouring Madness**, a plague of its own that deals
    what your Devouring Plague does. Yours stays where you put it, and the Tide deals 20% more to enemies carrying
    either.

  Client patch: update it.
- **Death Knight abilities dim while their runes are not ready**, as a spell short of mana does, on Blizzard's
  action bars and ElvUI's. They never did: the bars read the wrong spell from each button. Combo point finishers
  dim without combo points again for the same reason. Client add-ons: update them.
- **Server crashes fixed.** Several Legendary Runes did their work the instant a swing, hit or heal landed, while
  the server was still going through your buffs to see what else that hit triggered: when that work added or
  removed one of your buffs (a Void Knight's Void Edge and Void Charge most of all, on every swing), the server
  could crash and disconnect everyone. They now do it a moment later, once that check is done. The runes: Void
  Knight, Fel Commandment, Unbroken Onslaught, Nightmantle, Venomweaver, Ashen Pyre, Spellblade, Seraphic Form,
  Sworn Aegis, Ursoc's Champion, Echoing Thunder, Iron Reckoning and Stormreaver.
- **The Deathcaller gains a third plague.** While it is bound, Blood Strike infects with Blood Plague, and Plague
  Strike (in place of its Blood Plague) and Scourge Strike with the new **Rotting Plague** (Shadow damage every 3
  sec for 15 sec); every tick of it raises a Shadow Wraith and gives Runic Power like your other diseases, and it
  counts as a disease for your strikes and options. Hurled Wraiths now fly as great coils, half again Death Coil's
  size: icy blue for Frost Wraiths, violet for Shadow Wraiths; their ricochets fly too, and the Wraiths' area strikes
  (Plague Wraiths, Wraith Bomb, Restless Dead, Horn and Legion of the Dead) send a skull to every enemy they hit.
  **Death Coil always costs its Runic Power**: a waiting Wraith used to make it free, and one nearly always
  waited. Client patch: update it.
- **Spell auras sit on your character again.** On every HD race, shields, auras and ground rings floated about a
  hip's height above the character, and over-the-head marks sat inside the head. Client patch: update it.
- **Rune Diagnostics.** A rune's page has a Diagnostics button at the top left: it lists every ability the rune
  amplifies and by how much, the rune's own effects and their share, what happens to the rest of your kit, and
  what builds and spends the rune. The tuning on the medallion's tooltip shows again (it was hidden with the rest
  of the UI). Client patch: update it.
- **Shoulder pads in proportion on every HD race.** They were sized from the Night Elf's: far too small on Orcs,
  Gnomes and Dwarves. Each race now wears them at its own original size. Client patch: update it.
- **Hats fit Gnomes and Dwarves.** Brimmed hats sat back on a Gnome's brow with the skull showing in front, and a
  little high on Dwarves: helms are now sized from the skull as well as the whole head. Client patch: update it.
- **Every Legendary Rune rebalanced.** Each rune was tuned with the combat simulator so damage runes land near
  4,000 damage a second on one enemy (at most 12,000 on a pack) and healer runes double what their kit heals, with
  the rune's own effects about half of it: the rune's own effects, the abilities it builds on and the rest of your
  kit each get their own multiplier while it is bound (the Deathcaller, just reworked, is unchanged). Hover a rune's
  medallion in the Runes window to see its tuning. Client patch: update it.
- **Prestige needs only your specialization unlocked**: locked abilities and talents no longer stop a prestige (it
  starts the specialization over, clearing them with the rest). A locked specialization still has to be unlocked.
- **New race: the Void Elf (Alliance).** Exiled elves remade by the Void, starting in Northshire with the Humans
  (Common and Thalassian, Stormwind at Honored). Racials: **Spatial Rift** (open a rift that drifts up to 35 yards
  ahead, then step through it within 8 sec; 2 min cooldown, from when you use it), **Entropic Embrace** (your spells
  and abilities may raise your damage and healing by 5% for 12 sec), **Chill of Night** (1% less Shadow damage
  taken) and **Preternatural Calm** (your casts are never delayed by damage). Ethereal Connection (cheaper
  transmogrification) arrives with transmogrification. Void Elves wear retail's HD Void Elf models with every hair
  style (13 for men, 11 for women); the Features slider picks men's beards (7) or women's earrings (4), each with
  or without the tentacle ponytail, its void glow flowing along it as in retail, and every helm fits. Void Elves no longer turn into Orcs once in the world (the server cut their model's number short).
  Client patch and server: update them.
- **Nightmantle: Unseen Blade replaces Premeditated Dark** (a Shade option): Backstab no longer needs you behind
  your target, but costs 75 Energy (talents that lower its cost still do). Premeditated Dark was the weakest option
  in every simulation; if you had it picked, you have Unseen Blade now. Client patch: update it.
- **Helms fit every race's HD head.** Every race's helm was placed by the Night Elf's head: a Human's sat behind
  and above the head, a Gnome's around the neck. Each now sits where it did on that race's own original head,
  sized to the HD one. Client patch (patch-4.MPQ): update it.
- **Launcher 0.3.15 spots a new client version while open**: it checks every minute, whenever you come back to
  the window, and right after an install, update or repair, and flags Update at once. No more restarting the
  launcher after a Repair to see the update.
- **Every heal and rune effect works at full health.** Effects that followed only the healing that landed (the
  Wellspring's fill, the Wandering Mist's spill-over and their options, the heal procs on Firepit and Cache gear)
  now count the heal as cast, and heals that pick an injured ally (Chi-Ji's Crane's Gust, Dancing Mists, the
  Paragon's Holy Shock and Merciful Ground, Seraphic Flare, the Guiding Star's Earthen and Shared Light, Grave Ward,
  the rune tiers' extra heals) still pick the most injured first, but a full-health ally too when nobody is hurt.
  Healers can test alone.
- **The Deathcaller reworked: a ranged Death Knight that can perform.** Its kit ran on attack power a ranged Hero
  does not have. While it is bound, spell power drives your Death Knight spells (each point counts as 3.5 attack
  power for Death Coil, Icy Touch, Howling Blast, Death and Decay and your diseases). Each disease tick gives 5
  Runic Power, Death Coil readies a spent rune as a Death rune 30% of the time, and a hurled Wraith strikes for 50%
  of the Death Coil hurling it. Restless Dead, Horn of the Dead, Wraith Bomb and Legion of the Dead now scale with
  the Wraiths' strike. Client patch: update it.
- **Percentage bonuses add up instead of multiplying.** A Hero gathers talents from every class, and their
  percentages multiplied: ten +10% damage talents made 2.59 times the damage instead of 2. Now, for players, these add
  together within their kind: damage and damage-over-time talents on abilities, "% damage dealt" and "% healing done",
  % attack power (and ranged), % of a stat, and haste and cast speed (+25% and +30% haste: 55% faster, not 62.5%).
  Different kinds still stack on each other (attack power, then damage). Creatures are unchanged.
- **HD characters run properly again**: their walk and run played too fast for the speed they moved (up to 2.5
  times on a Dwarf), which looked like hopping. They now use the original models' movement speeds. Client patch
  (patch-4.MPQ): update it.
- **New mount: the Swift Phantom Stalker** (Reins of the Swift Phantom Stalker, item 910030): the Swift Spectral
  Tiger in a new spectral teal, body and saddle. A 100% ground mount (Expert Riding). Client patch: update it.
- **A rerolled capstone is never lost**: the new capstone is checked once the old one is gone and learned again if
  it went with it, and a Hero at level 60 or more without a capstone gets one at the next login.
- **Wildcard never takes abilities away.** Rerolling an ability no longer unlearns the ones that needed it (Ambush
  when Stealth goes, and everything chained from those): they stay. Instead nothing is ever offered without what
  it needs, and a reroll never brings something that needs the ability being rerolled away.
- **Fel Tempest hits much harder**: a Fel Storm strikes for 13% of attack power (was 1.25%). It was the weakest
  damage rune by far.
- **Returning Glaive hits harder**: the recall cuts for 120% of attack power plus 15% a Charge, the Anchored enemy
  50% more (was 10% plus 7%, double), and Chaos Strike deals 15% more a Charge on the Anchored enemy (was 5%). Most
  of the recall's power is in its base, so a full glaive no longer hits for 100K.
- **Recall Glaive no longer empties its action button**: catching the glaive puts Throw Glaive back on the bar.
  Recall Glaive now stays in the spellbook while the rune is bound; only the button swaps.
- **Demon Hunter abilities with two-handers**: any melee weapon in each hand now works, two two-handers included
  (Titan's Grip). Client patch: update it.
- **Dodge, parry and block: 25% passive, more through play.** What you have passively (the base chance, Agility,
  Defense, gear rating, talents, item effects) gives at most 25% of each. Abilities, procs and on-use effects (Evasion,
  Shield Block, a dodge trinket) add on top of that, past 25%: your rotation can push you over.
- **HD characters' shoulder pads at their race's size** again (they were drawn far too large).
- **Shadow Ambush works out of stealth**: the server still held it to Ambush's stealth rule. A newly learned Ambush
  rank no longer comes back in its place either.
- **New morph: the Void Elf woman** (`.morph 90212`): retail's HD Void Elf, her body texture in the model.
- **HD characters hold their weapons properly** (on retail's grip, turned as the hand holds it), and Undead keep
  their jaw whatever the facial choice.
- **Nightmantle reworked: Shadow Ambush.** The rune now turns Ambush into **Shadow Ambush**: your Ambush (its
  damage, talents and combo points) in combat, out of stealth, for 40 Energy and 3 Shades (free in Stealth, Vanish or
  Shadow Dance). Backstab and Hemorrhage still gather the Shades; every Ambush still calls a Shadow Clone (two from
  Stealth or Vanish). The 6-second Nightmantle at 5 Shades is gone: Ambush is no longer once a fight. Options: **Deep
  Shadows** holds 8 Shades for 60 sec, **Stepping Shades** makes Shadowstep's next Shadow Ambush free, **Premeditated
  Dark** spends 5 Shades on a Shadow Ambush for two clones, **Dance of Shadows**' Shadow Ambushes call two clones.
- **Every healer nerf reverted.** Healer abilities and healer runes heal and shield in full again (the 30% cut is
  gone), a rune heal is no longer capped at 40% of its target's health, the Healer role has its 60% spell haste back,
  and Guiding Light's star pulses for 45% of a Prayer of Mending again.
- **Vampiric Embrace and Survival Instincts are abilities**, rolled with the abilities (Survival Instincts once you
  have a feral form), never as talents.
- **Every race in HD.** Trolls and Gnome men join: all ten races, men and women, use retail's HD models (one look
  a race for now; the full customization choices, helms fitted to the new heads and exact weapon and shoulder places
  to come).
- **HD Undead and Tauren.** Undead (their bones showing through) and Tauren (manes, horns, jewelry, tails) men and
  women use retail's HD models too: every race now but Trolls and Gnome men.
- **HD Night Elves and Orcs.** Night Elf and Orc men and women use retail's HD models too. Night Elves carry retail's
  Demon Hunter animations (Blade Dance's three dashes, Fel Rush, the back flip, the glaive throws and strikes) for
  the Demon Hunter's spells: the old models' versions never actually loaded in game.
- **HD Humans and Gnome women.** Human men and women and Gnome women use retail's HD models too (Gnome men to
  follow), with retail's skin on the body as well as the face.
- **HD Draenei and Dwarves.** Draenei and Dwarf men and women use retail's HD models too (hooves, tails, horns,
  beards and braids included), like the Blood Elves: one look per race for now, the full choices to come.
- **Aspect of the Dragonhawk is rolled only with a ranged weapon.** Its dodge had anyone roll it (and tanks reroll
  it away); now a roll brings it only to a Hero holding a bow, gun or crossbow. Known already, or slotted as a card,
  it stays and comes as before.
- **Fixed: Heroes losing abilities at login.** Every login took away any ability whose need the Wildcard check did
  not see met (rolled before the new rules, or needing a spell that loads later) and rolled it anew. Logging in
  never takes an ability any more; only a reroll does, of what needed only the ability rerolled away.
- **Classless window: talents in the search, counted once.** The search box finds talents as well as abilities:
  the talent panel lists every class's talents that match (yours lit, with your ranks), and the Talents tab filters
  your own. Talent counts count each talent once (a 5/5 talent is 1, not 5): "Your Talents" and each tree's title,
  which now reads talents rather than points.
- **Talent buffs stack.** A Hero's talents from several classes no longer cancel each other out: Abomination's Might,
  Trueshot Aura and Unleashed Rage each add their attack power; Leader of the Pack and Rampage their critical strike;
  Moonkin Aura and Elemental Oath their spell critical strike; Sanctified Retribution, Arcane Empowerment and Ferocious
  Inspiration their damage; Swift Retribution and Improved Moonkin Form their haste; Tree of Life and Improved Devotion
  Aura their healing; Inspiration and Ancestral Fortitude their armor. Improved Icy Talons also stacks with Windfury
  Totem, and Demonic Pact and Totem of Wrath with Flametongue Totem.
- **HD character models, first test: the Blood Elves.** Blood Elf men and women now use retail's HD model: the new
  body, face (at full retail detail), eyes, hair and animations, wearing the same armor as before (old gear textures
  land in the right places; skin color shows on the body). For this test every face, hair style and hair color shows
  one look; the full choices, the other races, and helms fitted to the new heads follow.
- **Fixed across the board: magic damage no longer reads as a caster's only.** Wildcard gave an ability its roles by
  its damage, so every spell dealing magic damage was a Ranged one, and a Melee or Tank Hero never rolled the melee
  classes' spells: the Death Knight's Icy Touch, Death Coil and Howling Blast, the Paladin's Judgements, Exorcism and
  Hammer of Wrath, the Demon Hunter's fel abilities, the Shaman's shocks. Now a Death Knight's, Warrior's, Rogue's or
  Demon Hunter's magic damage is a fighter's (and a tank's, but the Rogue's); a Paladin's is a fighter's and a tank's
  besides a caster's; a Shaman's, Druid's or Monk's instant magic damage (a shock, Moonfire) a fighter's besides.
  GMs can see what each role rolls with `.wildcardroles melee|ranged|healer|tank`.
- **Tanks roll their magic threat tools now**: Avenger's Shield (never rolled for a tank: its Holy damage read as a
  caster's), Consecration, Holy Wrath, Shield of Righteousness, the Judgements, Exorcism, Death and Decay, Blood Boil,
  Icy Touch, Heart Strike, Rune Strike, Thunder Clap, Death Strike, Pestilence, Cleave and the Demoralizing Shout and
  Roar count as a tank's own abilities (three times as likely).
- **Talents that did nothing for a Hero, fixed:**
  - **Impurity** raises the attack power share of your other classes' spells too (Judgement, Consecration, Exorcism,
    Holy Shield...), not only the Death Knight's.
  - **Abomination's Might** no longer cancels out with Trueshot Aura or Unleashed Rage: they stack.
  - **Rage Mastery** (and Cat Form's Energy talents): Bear Form reset your maximum Rage to 100 until you relogged; it
    keeps your talents now.
  - **Reaping, Death Rune Mastery, Blood of the North** (Death Runes) and **Blade Barrier** work for a Hero.
  - **Death's Embrace, Shatter, Tundra Stalker, Rage of Rivendare** and the other "your spells" talents reach your
    other classes' spells.
  - **Ignite, Arcane Concentration, Winter's Chill and Sudden Death** trigger from any of your spells or abilities,
    not only the Mage's or Warrior's.
  - **Glyph of Death Strike** reads your Rage (Runic Power is Rage for a Hero; it did nothing).
- **Improved Tree of Life could never roll** (it needs Tree of Life, which a Hero has as an ability, not a talent);
  it now comes once you know Tree of Life, and as a talent for that ability. Every talent built on such an ability
  (Mangle's, Moonkin Form's...) too.
- **Frost Armor and Ice Armor are one ability**, as Demon Skin and Demon Armor are: Ice Armor comes with Frost Armor
  once your level reaches it, and is never rolled on its own.
- **Ancestral Healing** wards the target of a critical heal from any of your healing spells, not only the Shaman's.
- **Slotted cards:**
  - A card that has given you its ability or talent **leaves its slot** (you keep the card): rerolling that ability
    away no longer brings it back, so you are never stuck with a build you don't want.
  - A slotted card that waits only for something it needs (Ambush for Stealth, a finisher for a combo point builder)
    now has your roll bring that need, and comes on the next roll. Some players only got their cards by rerolling.
- **Wildcard rolls make sense now:**
  - **Nothing comes without what it needs.** Ambush and Garrote need Stealth, Dash Cat Form, Fel Domination a demon,
    Totemic Recall a totem, Aspect of the Dragonhawk and Trueshot Aura the Hunter's shots, Divine Favor and Tidal
    Force heals, Preparation the Rogue's cooldowns, Leader of the Pack a feral form, Arcane Power and Icy Veins the
    Mage's spells; Backstab, Ambush and Mutilate only while you wield a dagger.
  - **Talents need their ability.** Waylay (Ambush or Backstab), Torment the Weak, Lightning Overload, Safeguard
    (Intervene), Winter's Chill, Taste for Blood (Rend), Turn the Tables (combo points), Empowered Frostbolt, Death's
    Embrace (Drain Life), Lethal Shots, Sudden Death (Execute), Kindred Spirits (a pet), Impact (Fire Blast),
    Empowered Renew, Abomination's Might, and every talent whose words name an ability: it no longer comes for any
    ability of its class.
  - **What a reroll strands goes with it:** rerolling away an ability takes what needed only it (Ambush when Stealth
    goes), and rolls each anew at once, free.
  - **Roles weigh properly.** Your role's own abilities are three times as likely; a tank also rolls any damage (it
    all holds threat) and a healer spell damage, less often; tank-only abilities (Shear, Soul Cleave, Shield Slam,
    Revenge, Maul...) never come to a damage dealer, while Immolation Aura comes to both. Arcane Power and the like
    no longer come to a melee Hero. The lean toward your schools and resources is much lighter, so the same few
    abilities stop coming over and over.
  - **Vampiric Blood** comes as an ability, and the Hunter pet's **Growl** is no longer rolled.
- **Training dummies stay put**: every training dummy (ours and the cities') springs back to its place the moment
  anything moves it (knockbacks, grips, pulls, the runes' pulls); one moved before goes back on its own.
- **Death Grip** is in the Wildcard pool (Death Knights start with it, so no trainer ever offered it), from level 10.
- **No rune heal can restore more than 40% of its target's health in one hit (or one tick)**, however many healing
  bonuses are stacked behind it (reports of 100,000 heals). `.runedebug` names any heal the cap cut, and by how much.
- **Poison Bomb**: a 15 sec cooldown (was 30), and its cloud deals 16% of your attack power a second (was 12%).
- **Fixed: a rune's replacement left its base behind**: Red Communion's Blood Boil sat beside your own in the
  spellbook, and your own could be cast off its cooldown. Every rune's replacement now overwrites its base until the
  rune is removed (the base hidden from the spellbook and not castable, back as it was when the rune goes).
- **Sheltering Light** (Guiding Light) shields for half of the heal as it lands (it came to 20-25%).
- **The Warlock's Death Coil is now Mortal Coil**, so it and the Death Knight's Death Coil are no longer taken for
  one another (the same trouble the two Metamorphoses had).
- **Demon Hunter abilities** that need two weapons now say so: "Requires a one-handed weapon in each hand."
- **Nature's Grace**'s tooltip says what it does now: your Nature and Arcane spells' critical strikes, any class's.
- **The Ironbound Colossus (wave 60) is rebuilt as the Firepit's first true wall**, for a group of five:
  - **Forge Heat** burns everyone every 2 seconds, and climbs the longer the fight goes.
  - **Ironbreaker**: a cone before it that hits for over half your health and leaves you **Brittle**: caught again
    while Brittle, you die. Everyone gets out of the front, the tank too.
  - **Molten Rupture** under three of you, leaving burning pools; **Magma Conduits**, lines across the arena.
  - **Forge Hammer**: a blue circle on someone other than the tank: stack in it. Its blow is split among everyone
    inside (three of you take about half your health each; alone, it kills). Nobody in it: it hits everyone.
  - **Core Shatter** (70% and 35%): it takes no damage while three **Slag Cores** feed it and shockwaves roll out in
    bands. Kill every core in 20 seconds to expose it; miss one and **Overpressure** blasts everyone for half their
    health and makes it stronger for the rest of the fight.
  - **The forge breaks open** at 25%: the arena's edge burns inward, closer every 8 seconds, and the heat climbs.
  - **Flame Vents**: every 55 seconds it charges to the middle of the arena and three walls of flame rise from it to
    the edge, splitting the arena in three; after a 3 second warning they **spin** smoothly for 30 seconds, and you
    must keep ahead of them (25% of your health a second inside one).
  - It has **2.5 times** a major boss's health, is **immune to all damage** while its cores shield it, and
    **Overpressure** now hits for 90% of your health.
  - Fixed: the Slag Cores spawned as the arena's Spectators (unselectable, with almost no health); they are their
    own creature now, each with 2.5% of the Colossus's health.
- **Firepit procs:** the older pieces' weapon procs (Ironfoe's Fury, Empyrean Haste, Thunderfury, Nightfall) now
  come a set number of times a minute, so a slow weapon procs as often as a fast one (they rolled 3-8% a hit and all
  but never came on a two-hander). The Fireforged effects' procs can now be watched: with `.runedebug` on, each
  roll and proc is told in chat.
- **Fixed: Nature's Grace only answered the Druid's own spells:** it now triggers on a critical strike with any of
  your Nature or Arcane spells, whatever class they come from (Lightning Bolt, Arcane Blast, Chain Heal...).
- **Fixed: Firepit and Smoldering Cache items lost their extra effects when linked in chat:** a linked piece now
  shows its effects (Crusader, Ironfoe's Fury, its minor effect...) on the tooltip, as it does in its owner's bags.
  Both the sender and the one hovering need the updated client add-ons.
- **Poison Bomb hits three times as hard:** its cloud deals 12% of your attack power as Nature damage each second
  (was 4%), still adding a Toxin a second to every enemy in it.
- **Healing for healers is cut by its abilities and runes, not the Healer role:** the Healer role no longer says
  "Healing done reduced by 30%". Instead the healers' abilities (every heal the game rolls for the Healer role, and
  what they trigger: Prayer of Mending's, Earth Shield's, Healing Stream's...) and the healer runes' heals and
  shields are 30% smaller, whatever your role. A healer heals as much as before; a tank's or damage dealer's own
  healing (Death Strike, leech, potions, bandages) is no longer cut if they pick the Healer role, and no longer
  cut at all otherwise.
- **The Venomweaver:**
  - **Poisons and Shaman weapon imbues stack:** with the rune, a weapon can hold a poison and Windfury, Flametongue,
    Frostbrand or Earthliving at once: the poison is the weapon's coating as usual, the imbue sits beside it.
    Without the rune, one as before. (Fixed the same day: the first version put the poison where the game keeps an
    added gem socket, so the poison showed as an empty Prismatic Socket and seemed not to apply.)
  - **Envenom works with any poison:** an enemy with any of your poisons (Instant, Wound, Crippling, Mind-numbing,
    Deadly or the Venomweaver's Toxin) can be Envenomed, not only one with Deadly Poison. Deadly Poison's doses still
    raise Envenom's own damage.
- **The Void Knight weaves every shadow spell, not only the Priest's:**
  - The Warlock's Shadow Bolt, Corruption, Curse of Agony, Death Coil, Shadowburn, Haunt, Unstable Affliction and
    Seed of Corruption, and the Death Knight's Death Coil, now take a Void Edge (instant, through your weapon, a
    Weave) and charge your swings, as the Priest's shadow spells do.
  - **Shadow Bolt, Death Coil, Shadowburn and Haunt** at 5 Weaves are Void Rend too, not only Mind Blast.
  - Void Rend spreads your **Corruption** as well as your Shadow Word: Pain (Unending Pain renews both).
  - The rune can now be built from Warlock or Death Knight shadow spells as well as the Priest's (client patch:
    update it).
- **Guiding Light heals far less per hit:** the star's pulse is now 25% of a Prayer of Mending (was 45%), and
  everything sized off it shrinks with it (its arrival, the splashes, every farewell): each star heal is 44% smaller.
  Most of what it cut was overhealing (client add-ons: update them for the rune's text).
- **Fixed: the strongest poisons could not be used at 60:** the poisons past level 60 (Instant VII-IX, Deadly VI-IX,
  Wound V-VII, Anesthetic I-II) now need the level Wildcard asks for their ranks: 40 plus the levels past 60, at most
  59 (Instant Poison IX: 59, from 79).
- **Fixed: Elemental Mastery stayed unusable** after its cooldown: its cooldown waited for its instant cast to be
  used. It now starts as you cast it, like any cooldown (client patch: update it).
- **Rerolls give your slotted cards first:** slotted Skill and Talent Cards that levelling did not deliver (more cards
  slotted than abilities or talents rolled by 60) now come with your next rerolls, before any random roll, until
  every slotted card has come.
- **Fixed: rune options that need a passive talent never unlocked** (Ancestral Seraph needing Ancestral Awakening, and
  every option like it): the runes only looked at learned spells, and a passive talent is kept apart from them. They
  now count your talents too, and Ancestral Seraph's bonus reads your Ancestral Awakening's rank.
- **The Venomweaver's new abilities:**
  - **Venom Burst** takes Fan of Knives' place: a burst of venom around you, Nature damage, 2 Toxin and both
    weapons' poisons on every enemy within 10 yards (Fan of Knives' talents raise it).
  - **Poison Bomb** (taught by the rune): a poison cloud for 6 sec that burns and adds Toxin every second.
  - **Lethal Dosage** (taught by the rune): doubles the target's Toxin and sets your Deadly Poison there to 5.
  - **Assassin's Edge** takes Hunger for Blood's place (if you have it): for 10 sec your Rogue abilities apply every
    poison you know.
  - Envenom's burst is now the **Toxin Burst**; the rune's numbers were retuned to stay in its band.
- **Nights are less dark** (Emberforge Engine 0.29): the night darkens the scene less (to 68% of its light, from 55%),
  and what the game already leaves deep in shadow is no longer darkened further, so zones that are dark by night
  (Orgrimmar's canyon) keep their detail instead of sinking to black. Emberforge FX's "Night and shade darkness"
  still sets your own amount.
- **Emberforge FX settings** (Interface Options, AddOns, Emberforge FX; or `/effx`): turn the Emberforge Engine off,
  turn its water, atmosphere and lights on or off, and set how strong each part of the look is, from 0 to 200% (100%:
  as Emberforge made it): wave height, ripple rings, bloom, haze, the night's darkness, the colour grade, the
  vignette, contact shadows and light strength. Kept for your account; changes show at once (Emberforge Engine 0.28;
  update the client).
- **The Firepit is harder, by numbers, not by bigger hits:** waves bring many more enemies (4 + a third of the wave,
  up to 24, plus one for each other Hero: wave 30 brings 14 instead of 9, wave 60 24 instead of 12), more of them on
  the field at once (12 and 5 more a Hero, instead of 8 and 4) and reinforcements every 2 sec instead of 3. Each enemy
  has a fifth less health and the late waves' hits grow slower: the danger is sustained damage from a crowd, not
  one-shots.
- **Boss ground attacks are punishing:** the warned blows a boss lays on the floor (cleaves, eruptions, the Searing
  Nova, halves and thirds of the arena, kegs, cannonballs, lines) hit 1.6 times as hard at waves 5-15, 2.2 at 20-30,
  2.6 at 35-45 and 3 times from wave 50, up to 85% of your health: from full health you live through one, but caught
  low it nearly one-shots you. Get out of the red.

## 2026-11-30: Seventeen New Runes

Seventeen new Legendary Runes, each tuned with the combat simulator to its role's band, each with its own painting.
Client patch: update it.

**Melee**
- **Venomweaver** (Rogue, single target): poison hits and Mutilate build Toxin; Envenom bursts it and a venom cloud
  coats the enemies around with your poisons.
- **Nightmantle** (Rogue, single target): Backstab and Hemorrhage gather Shades; at five you dance in the shadows,
  and each Ambush calls a Shadow Clone that mirrors your strikes.
- **Tempest of Steel** (Warrior, AoE): Whirlwind sets Steel Cyclones spinning through the pack; Heroic Strike and
  Cleave whip them.
- **Wildfire Trapper** (Hunter, single target): traps and Black Arrow load Wildfire Bombs; Raptor Strike throws the
  whole satchel.
- **Fel Tempest** (Demon Hunter, AoE): Blade Dance and Eye Beam raise Fel Storms that leap enemy to enemy, harder for
  each one they strike.
- **Plaguefield** (Death Knight, AoE): Death and Decay rots the ground, infecting everything in it; Blood Boil and
  Heart Strike erupt it.
- **Spellblade** (Mage, single target): a battlemage: your swings take the school of your last spell and build
  Charges; Fire Blast, Arcane Explosion and Frost Nova discharge them.
- **Spirit Triad** (Monk, AoE): your AoE strikes call the spirits of Fire, Storm and Earth; the third bursts with you.
- **Void Knight** (Priest, single target): swings and shadow spells weave together: a swing makes your next shadow
  spell instant and strike through your weapon, each spell charges your swings, and five Weaves make Mind Blast a
  Void Rend. Mind Flay becomes Void Lash, an instant melee lash.

**Ranged**
- **Magma Heart** (Shaman, AoE): Chain Lightning and Lightning Bolt fill the Heart from Flame Shocked enemies; Lava
  Burst erupts it and leaves a Lava Pool that spreads Flame Shock.
- **Infernal Legion** (Warlock, single target): your bolts call Wild Imps; Soul Fire casts faster for each and
  implodes them all.
- **Penitent Flame** (Priest, single target): Holy Fire lights the Flame, Smite fans it with Fervor, the next Holy
  Fire absolves it.
- **Exorcist** (Paladin, AoE): a ranged Paladin: Exorcism hallows the ground; Judgements and Holy Wrath detonate it.
- **Deathcaller** (Death Knight, single target): a ranged Death Knight: your diseases raise Wraiths; Death Coil hurls
  them, ricocheting.
- **Thornstorm** (Druid, AoE): Moonfire and Insect Swarm plant Thorns that spread; Hurricane pulls the pack in and
  tears them out.
- **Soul Harvest** (Warlock, single target): Corruption and Unstable Affliction harvest Soul Fragments; Drain Soul
  reaps them.
- **Fel Barrage** (Demon Hunter, AoE): a ranged Demon Hunter: Throw Glaive hangs Fel Glaives over enemies that fire
  bolts; Eye Beam overcharges them.
- **The Fel Tempest's storms are our own fel green tornadoes** (they borrowed the desert's tan sand vortex): two
  glowing funnels turning opposite ways, wind flowing up them, churn at their foot, fel fire about them.

## 2026-11-29: The Rune Rework

- **The Firepit's floor effects, redone** to look like the game's own: soft smoky fills that thicken to the edge,
  ragged glowing rims that breathe, molten cracks that split the ground (broken, uneven fissures with heat bleeding
  out), claw gashes for physical blows, painted runic sigils and curling smoke. Two colours only for now: red for
  danger, light blue for everything else.
- **Lines are one effect**, not pieces laid end to end: each line (Powder Line, Crushing Line, Cinder Winds and its
  wall of fire) is drawn whole, its timer growing across all of it. Client patch: update it.
- **The level-up letters come once:** Learn to Ride (Randal Hunter and the others), Learn to Fly (Hargen
  Bronzewing) and the rest no longer arrive again after you prestige.
- **Tanks deal 15% more damage** to creatures while holding a tank rune (Echoing Thunder, Ursoc's Champion, Red
  Communion, the Primal Worldwarden, the Black Covenant, Iron Reckoning, the Sworn Aegis, the Soul Reliquary):
  everything they and their pets deal (abilities, swings and runes), as most of a tank's damage is their own
  abilities.
- **Specializations show their icons:** an owned specialization with an icon chosen shows it in place of its
  numeral (I to IV), in the list and on its page; and the page opens on your active specialization.
- **The Firepit's wave tracker is bigger and clearer:** on the Firepit's painting, the wave and its clock in large
  type, a thicker timer bar, the enemies and Heroes standing, the enemy forces with larger icons, the news and the
  affixes. The results window is larger too. `/firepit scale <0.6 to 2>` sizes all the Firepit's windows (kept per
  character).
- **Fixed: talents skipped the runes' replacement abilities.** The abilities a rune puts in another's place now count
  as that ability for your talents, rune tiers and their effects:
  - **Trueshot** is Aimed Shot: Barrage, Improved Barrage, Marked for Death, Mortal Shots, Piercing Shots and the
    rest raise it (its pierce too), and Aimed Shot's cost and cooldown cuts (Master Marksman, the Glyph, rune
    tiers) apply.
  - **Verdant Embrace, Reversion and Dream Breath** are Binding Heal, Renew and Prayer of Healing: Spiritual
    Healing, Improved Renew, Divine Providence and the like raise them.
  - Every replacement (Trueshot, Pistol Shot, Sabre Slash, Broadside, Ball Lightning, Storm Lance, Thunderbomb,
    Magma Breaker, the Scarlet Benediction's, Seraphic Flare, Dawn Vow, Recall Glaive) takes its base's rune tier
    bonuses and effects ("Aimed Shot cools down faster", "Steady Shot crits cut Aimed Shot's cooldown"...).
- **Wild Hunt's Spectral Beasts** now hit harder with whatever raises your pet's damage (Unleashed Fury, Kindred
  Spirits, Bestial Wrath, your pet's own talents).
- **No more dead zone for shots:** Auto Shot, the Hunter's shots and stings, Shoot and Throw can now be fired at an
  enemy in melee range (they needed you at least 5 yards away). Client patch: update it.
- **Fixed: the stable master did not work** with your pet out: the stable window took a Hero's tamed beast for a
  demon and showed no pets and no slot to buy. It now works as a hunter's (client patch: update it).
- **New ability: Poisons** (Rogue, level 20), rolled or slotted as a card once you know any Rogue ability: buy the
  rogues' poisons (Instant, Deadly, Wound, Crippling, Mind-numbing) from poison vendors and coat your weapons with
  them. Envenom now comes once you have Poisons.
- **Fixed: Judgements came without a Seal.** Judgement of Light, Wisdom and Justice are now only rolled or given by
  a card once you know a Seal (any of them).
- **Fixed: Focused Rage cut only the Warrior's abilities.** It now also makes Bear Form's (Maul, Swipe, Mangle,
  Lacerate, Bash, the Roars, Feral Charge), the Death Knight's (Death Coil, Frost Strike, Rune Strike, Mind Freeze,
  Hungering Cold) and the Demon Hunter's (Chaos Strike, Blade Dance, Eye Beam, Chaos Nova, Fel Barrage) Rage
  abilities cheaper, and the tooltips show it.
- **Fixed: the Mangle card taught only Mangle (Cat).** The card now shows the Mangle talent and teaches Mangle (Cat)
  and Mangle (Bear) together; it comes once you can use either (Cat Form or Dire Bear Form). Cards for an ability with
  versions now teach every version you can have (both Swipes; Bloodlust or Heroism, your faction's: the Alliance
  never got it from the card). The Mangle card is Legendary, as it was meant to be.
- **Fixed: Demonic Aegis did not raise a Demon Armor or Fel Armor already up** (it said 65 spell power, you had 50
  until it ran out); it now does as it comes, and Fel Armor's healing always matches its spell damage.
- **Immolation Aura** (Demon Hunter) deals half as much: 10% of your attack power a pulse (was 20%).
- **The look of the world is locked in** (Emberforge Engine 0.27): the water, rings, waves, lighting, haze and
  colour are set for everyone, the engine's atmosphere is on, and the engine's settings panel (Home) is for Game
  Masters only.
- **Fixed: the Festering Host raised no Husks** unless the enemy carried both of your diseases; any one of your
  Frost Fever or Blood Plague now does, and the rune asks for Icy Touch or Plague Strike to bind.
- **Fixed: the new melee runes did nothing on training dummies** (and other attackable enemies that are not
  hostile): Crimson Tempo, Festering Host, Returning Glaive, Condemned, Final Verdict and Rising Dragon.
- **Clearer rune summaries** for the new melee runes (what to do, in order: the Festering Host now says it needs
  your Frost Fever or Blood Plague on the enemy), and the Festering Husk's name is just "Festering Husk".
- **Fixed: the Sanctified Paragon's storm wall stayed 8 yards wide** whatever its reach: it now matches it (4 yards
  with Hallowed Footsteps, 12 with Boundless Sanctity, and 4 more for a moment after Consecrated Charge), embers and
  all; the crown of light stays over your head.
Every Legendary Rune was redesigned with the combat simulator, and twelve new ones join them. **Your rune options
were reset: pick them again.**

- **One AoE rune and one single-target rune for each class family**, each tuned to a band: single-target runes win
  on a boss, AoE runes do about twice as much on a pack. Healers each have a job (heals over time, tank healing,
  smart healing, triage, burst, battle healing, absorbs, crits), and tanks each lean on one defence (maximum health,
  armor, avoidance, block, leech, control, the party's bodyguard, stored healing).
- **Twelve new runes**: Crimson Tempo and Condemned (Warrior), Festering Host (Death Knight), Returning Glaive and
  Soul Reliquary (Demon Hunter), Final Verdict and Sworn Aegis (Paladin), Ashen Pyre (Warlock), Silver Aegis and
  Thousand Whispers (Priest), Rising Dragon (Monk) and Seraphic Form (Priest or Druid).
- **Biggest changes**: Trueshot builds Aim from Steady Shot and Arcane Shot for one big shot; the Wild Hunt's beasts
  scale from your ranged attack power and Multi-Shot looses one at every enemy; Howling North is a frost gale that
  grows with your Frost strikes and breaks as the Howling Storm; Echoing Thunder is the avoidance tank (dodges,
  parries and blocks charge Thunder, Revenge and Thunder Clap release it; no Shield Slam); the Wellspring sits on
  your Riptide target and fills from every heal on them (no Earth Shield); the Hungering Rift opens up to three Rifts
  and Seed of Corruption opens them; Sanctified Paragon's aura deals a full Consecration tick; the Evergrove's extra
  Rejuvenations are no longer three times too strong; Red Communion's leech is capped.
- **Rings on the water** (Lighting on, Emberforge Engine 0.26): thin rings drift out from rocks, shores and your
  own legs where they meet the water (*Rings* in the engine's panel: strength, spacing, speed, reach).
- **Waterfalls redrawn for the high-quality water**: Northrend's waterfalls (Sholazar's among them) get new
  painted textures: clean white falling water and foam instead of grey blotches, and the foam at a fall's foot is light
  crests over the water instead of a tan mat hiding it. Waterfalls, fountains, sprays and streams across Azeroth, Outland and
  Northrend are repainted the same way. The ripple ring and wake around you in water are
  redrawn too.

## 2026-11-27: The Firepit Ignites

- **Waterfalls on the high-quality water** (Lighting on, Emberforge Engine 0.25): a waterfall's foam and spray now
  sit on top of the water instead of sinking under it as a pale, rippled stain, and even shallow water tints the
  ground under it and keeps a little of its reflection, so a sunlit pool a foot deep reads as water (*Shallow water*
  in the engine's panel).
- **Rune fixes found by the combat simulator** (tools/sim):
  - **Lava Lash works with any weapon**: a two-hander, or a one-hander and a shield (it strikes with the main hand,
    Flametongue's bonus kept). Primal Worldwarden's Worldguard and its Lash options now work together.
  - **Options that could never work**: Earthshock Roar (Earth Shock can be cast in Bear Form with Ursoc's Champion),
    Rending Maul (now needs Mangle), Lifebloom Hide (now needs Regrowth), Phoenix Claws, Predator's Chill, Clawing
    Cold, Moonfrost and Flamefang (their spells in Cat Form), Resonant Strikes (Lava Lash echoes too), Jade Current
    (Chain Heal woven into Soothing Mist, instant) and Arcane Powder (now Pistol Shot to Pistol Shot).
  - **Tanks**: Ursoc's guard and Black Covenant's Siphoning Ward count their shields right; Shockwave Reckoning gets
    its Shield Slam share.
  - **Healers**: Renewing Current, Guiding Trail, Afterglow, Reversion, Dream Breath, Lingering Light and Vivify's
    splash no longer take the Healer role's 30% twice; Guiding Light's star heals when placed.
  - **Casters**: Hollow Congregation's echoes crit with the Hero's chance, and with Possession keep to their own
    enemy; Arcane Mind's Unbound Mind missiles are no longer doubled, Lingering Equation pays its 30% once and the
    Insight volley follows the hasted channel; Shadow Bolt renews the Hungering Rift, every third lash (and
    Eventide's fourth tick) always lands, Necrotic Appetite adds to Death Coil's renew; Splinterstorm adds its cone
    to the splash; Satellite reaches 40 yards; Elune's Guardian's Lunar Flock wound, Sentinel and Moonpiercer fixed;
    Sanctified Paragon's Judgment bonus fires; Ball Lightning arcs for the Stormbound Conduit.
  - **Physical**: Sabre Slash costs 30 Energy; Trueshot's pierce and Ricochet, Loaded Steel and the Blazing Bleed,
    Ghostfang and Open Wound ticks no longer take armor twice; Ferocious Bite extends Cinder Wound up to its 6 sec.
- **Fixed: the Rune of the Wandering Mist did nothing past level 10.** Its effects only answered the first rank of
  Soothing Mist, Vivify and Enveloping Mist; they now work with every rank.
- **Firepit scaling**: enemies now hit harder as the waves climb (from wave 30, and much faster after 45), and groups
  face a steeper curve: each extra Hero adds 80% enemy health (was 55%) and 10% enemy damage. Alone the curve stays
  gentle until wave 45.
- **Armor fixed at its source**: "armor from items" bonuses from different classes (Frost Presence, every Toughness,
  Thick Hide) now add together instead of multiplying, and Bear and Dire Bear Form's armor bonus counts only the
  armor of your cloth and leather pieces, as its tooltip says. A plate tank in Dire Bear Form with every bonus had
  about 11 times their items' armor (over 100,000); now about twice. A leather bear keeps what a druid has.
- **Primal Worldwarden**: the Earthen Command shield no longer grows without limit when refreshed (it tripled what
  was left each time).
- **Storm Lance** (Stormbound Conduit): now strikes up to 5 enemies for 30% of your power, 10% more a charge held
  (was every enemy in its line, 60% and 20%).
- **Heals work on full-health allies**: rune effects and talents that follow your heals (Echoes, Mists, the Paragon,
  Thunder, the Evergrove, Vivify's splash and more) now trigger and scale from the heal you cast, even when it
  overheals.
- **Healer balance**: the Healer role heals 30% less, and the Ranged and Healer roles no longer get 60% spell haste.
- **Faster casting rolls more often**: talents that cut the cast time of an ability you know, or add spell haste,
  are three times as likely to roll.
- **Prestige is per specialization**: it resets only the runes of the specialization you prestige, and only that
  specialization's locked abilities and talents stop you.
- **Class fixes**: Magma Breaker works with a two-handed weapon; Maelstrom Weapon stacks with any weapon; Berserker
  Stance, Summon Succubus and Summon Felhunter can be rolled; Fel Armor now adds healing as well as spell damage; the
  Demon Hunter's Metamorphosis is now **Fel Metamorphosis**, so it no longer replaces the Warlock's.
- **Gear**: healer gear can roll Spirit (Firepit and Emberforge Cache, plate included), and every Firepit and Cache
  piece now carries a small green Equip: bonus for your role (spell or attack power, critical strike, haste, defense,
  dodge, armor penetration, mana and more). Epic Firepit pieces keep their bonus effect as well.
- **Classless window**: a **Hide locked** box hides locked abilities and talents; talents are sorted alphabetically;
  rerolling a talent no longer empties and reshuffles the whole list.
- **One auction house for both factions.**
- **Firepit spoils fixed**: a loot wave's boss that waited for room to spawn no longer loses its spoils, a wave no
  longer moves on while such a boss is still to come, spoils you earned are mailed if you leave the run before its
  end, and a long run's spoils are never cut short.
- **Scarlet Benediction fixed**: healing an Echoed ally who was full or nearly full no longer fails to spend the
  Echo, so Benediction now builds to 5 and releases its Crimson Burst. Echo repeats and the Burst are sized from your
  heal as cast, not what was left after overhealing.
- **Scarlet Benediction: Scarlet Bloom and Echo Chamber trade places**, so Scarlet Bloom can be taken with Reversion
  (it was in Reversion's own slot, so the pair could never be combined). If you had picked either, choose again.
- **Scarlet Benediction's effects are all red now**: Verdant Embrace, Reversion, Dream Breath, Spiritbloom, Temporal
  Anomaly, Stasis and the Echo glow in the rune's crimson instead of the Evoker's greens and bronzes.
- **A new Firepit loading screen**: the arena's gate opening on a packed, burning ring.
- **The cache is the only loot**: enemies and bosses in the Firepit no longer drop items, coin or skins; everything
  you earn waits in the end-of-run cache.
- **A new end-of-run cache**: the Spoils of the Firepit now come in a grand challenge chest, which opens as you
  loot it.
- **Potential Rewards, corrected**: the Firepit panel now shows the real rewards with fitting icons: the Spoils
  chest, Rare and Epic Fireforged gear, and Titanforged (the leaderboard isn't a reward, so it's gone from there).
- **The bosses speak**: every boss has its own words as it enters the Ring and its own last words as it falls (Grizzle,
  Lord Roccor, Bael'Gar, Emperor Thaurissan and the rest), and the five major bosses also call out their phases and
  their enrage.
- **Attacks look like what they are**: lines explode along their whole length, cones burst across their width (dust
  for a physical blow), rings blow in a ring, and the arena's halves and thirds erupt all over, with the ground
  shaking under you as they land.
- **Clear floor warnings**: every attack's area now shows on the arena floor as a glowing decal, a faint fill with a
  bright rim, with an inner fill that grows to the rim as the blow comes (it lands when it reaches the edge). Circles,
  rings, cones, lines and the arena's halves and thirds all have their own shape, and the decals draw over the floor
  and props so nothing hides them. They come in six colours for what an area means: red-orange to get out of, blue to
  stand in (the Ring of Embers' safe middle), gold to share, green for helpful areas, violet for special mechanics
  and icy blue for frozen ground.
- **Textured warnings**: decals can carry a texture over their fill: a runic sigil (turning slowly on circles), molten
  cracks, hazard stripes, or a smoky swirl. The Searing Nova swirls, Molten Ground and the arena's halves and thirds
  crack, cleaves and lines are hazard-striped, and the Ring of Embers is a runic ring.
- **Ladder bosses' attacks restored**: from wave 15, the ladder's bosses use their eruptions and novas again (adding
  their dialogue had switched them off).
- **Enemy Forces tracker**: the tracker shows the living enemies with an icon and a count for each kind (a skull for
  the boss, a shield for tanky enemies, a sword for melee, a bow for ranged, a wand for casters, a cross for healers),
  the reinforcements waiting (INCOMING when the field is empty but more are coming) and a badge for Bolstered or
  Mending enemies.
- **Fewer specials at once**: across overlapping waves, at most 1 healer alive to wave 15 (2 after) and 2 ranged enemies
  to wave 15 (3 to wave 30, 4 after); extra picks become frontliners.
- **The stands are full**: a crowd of the dungeons' creatures watches from the seats, cheering each wave, roaring as
  bosses enter and fall, getting louder in Carnage's last 30 seconds, and laughing at a wipe. Purely cosmetic.
- **Fireforged gear, reforged**: the spoils of waves 15 and 30 are **Rare**; from wave 45 they are **Epic**, each with
  exactly **one bonus effect** chosen for your role and build (never one you can't use: no block bonus without a shield,
  no mana bonus without mana).
- **58 bonus effects** across Tank, Healer, Melee, Ranged and Hybrid pools: steady stats (spell power, attack power,
  ratings, block value, armor, regeneration), small percentage boosts (direct heals, heals over time, melee abilities,
  auto-attacks, direct spells, ranged abilities, spells over time) and procs (15% chance, 30 sec apart: bursts of power,
  haste, crit, dodge or defense, absorb shields, mana, a Thundering Strike). Every number scales with the piece's item
  level and shows on its tooltip.
- **Fireforged armor has its own look**: the Firepit's armor is a set of its own, no longer the Emberforge Cache's.
  Cloth wears the crimson Nemesis look, leather Bloodfang, mail Dragonstalker and plate the black-and-red Battlegear
  of Wrath (pieces you already have change too).
- **Fixed**: a client crash during the Ashfleet Captain's fight (an Ashfleet Deckhand's texture was too large).
- Floor warnings no longer float over the arena's walls and fences, the powder keg's hazard stripes are thinner and
  softer, and exploding kegs and cannon lines no longer flood the screen in white.
- **Floor warnings now show at their real size every time** (they sometimes appeared tiny, or visibly stretched
  out), and their fill expands smoothly from the middle (a cone's tip, a line's centre) to the edge, filling it
  exactly as the blow lands, with a bright leading edge so it stands out. Lines are one solid strip, no seams.
  Cannonball circles are bigger (6 yards, 7 in the Captain's Final Stand), and the powder keg's warning is a plain
  circle that fills as its fuse burns.
- **Disconnects and restarts no longer strand you in the Firepit**: logging back in to an arena whose run has ended
  sends you home. Your best wave is saved as each wave is cleared, not only at the end, and if you log out mid-run,
  the spoils you had earned (or hadn't taken from the chest yet) are mailed to you.
- Fireforged bonus effects show in green on item tooltips, like an item's Equip: lines.
- **Titanforged** pieces now carry a **prismatic socket** instead of doubled stats. Old Fireforged pieces keep what they
  have; the old famous-proc modifiers no longer roll.
- **Marked for Carnage**: at waves 45, 60, 75, 90, 100, 105 and every 15 after, the boss must die within 5 minutes or
  the arena detonates. The tracker shows the clock, with warnings at 2:00, 1:00, 0:30 and a final countdown.
- **Five new major bosses**, each with telegraphed attacks and health phases:
  - **Wave 45, the Ashfleet Captain**: he runs out six cannons and powder kegs round the rim and fires a salute as he
    enters, and the fight never lets up:
    - **Lit Powder Kegs** roll in near you every 14 sec (two in groups of 3 or more). Each has a 12 sec fuse shown on
      the floor; ignore it and it blows for 35% of your health within 10 yards. Destroy it in time, or destroy it
      within 8 yards of the Captain to blast him (5% of his health) and stun him for 3 sec.
    - **Ashfleet Deckhands** board from his cannons every 25 sec, two plus one for every two more Heroes.
    - **Stray cannon fire** lands around the arena every 7 sec.
    - Powder Lines go up in a chain of explosions racing out from him, and his Cutlass Sweep blasts dust across the
      cone.
    - At 70% and 35%, **Trial by Fire** brings real cannon fire: cannonballs fly from the rim to land under every Hero
      and around the arena, exploding as their warnings fill, while he takes half damage.
    - At 30% his **Final Stand** blows the arena with a blast that shakes the ground, he grows, kegs come every 10 sec
      and deckhands every 15, and his guns fire a Broadside at every Hero every 9 seconds until he falls. His cannons
      blow with him.
  - **Wave 60, the Ironbound Colossus**: Ironbreaker cones and Molten Ruptures; Shatter the Core at 70% and 35% leaves
    its core exposed (20% more damage taken); its forge grows unstable at 25%.
  - **Wave 75, the Cinder Matron**: Scorching Spit, Rending Mandibles and Cinderweb lines held by Web Anchors you can
    break; Webstorm at 65% and 30% takes her out of reach.
  - **Wave 90, the Furnace Warden**: Warden's Crush, Furnace Vents and Divided Furnace (half the arena burns,
    alternating sides); Furnace Cycle at 70% and 35%; Meltdown at 25%.
  - **Wave 100, the Firepit Champion**: cleaves, Blazing Shots and Challenge the Crowd; changes weapons at 75%, 50% and
    25% (Ironbreaker lines, the Ashen Glaive's ring, the Executioner's arc); at 10% the arena's edge ignites.
- After wave 105 the five return in turn on every Carnage wave.
- **World affixes**: the arena itself changes as you climb. A new affix enters at waves 10, 20, 30 and 40; from wave 50,
  every 10 waves the oldest gives way to a new one (four at most). The order is the same for everyone each week, and the
  tracker lists the active ones.
  - Affixes stay with you instead of coming and going: most leave something on the floor (burning pools, walls of
    fire, frozen ground, fire trails) or build up (Bolstering, Vengeful Flame, a spreading Brand). Everything they
    leave shows as a clear decal on the floor instead of smoke.
  - **Molten Ground**: every 14 sec the floor erupts under every Hero (15% of max health within 4.5 yards) and leaves
    a burning pool for 40 sec (4% a second). Pools pile up, 14 at most: the floor fills.
  - **Cinder Winds**: every 22 sec a burning wind blasts a lane 14 yards wide across the arena after a 4 sec warning:
    20%, slowed 50%, and a wall of fire stays in the lane for 12 sec (5% a second).
  - **Searing Brand**: every 20 sec a Hero (two in groups of 4 or more) burns for 3% a second, 1% more each second
    (8% at most), for 12 sec, and the Brand spreads to anyone within 8 yards. Get 8 yards away from everyone (solo:
    from where it struck) for 3 sec to put it out.
  - **Emberfall**: every 18 sec embers fall under every Hero and on 5 more spots: 20% within 5 yards, each leaving a
    burning pool.
  - Two arena dangers never go off within 3 seconds of each other, and the revival spot stays safe.
- **Ten more affixes join the rotation**:
  - **Bolstering**: every enemy that falls bolsters the enemies within 25 yards: 12% more damage and health a stack,
    up to 10. Kill them together.
  - **Mending Embers**: every 20 sec an enemy mends every enemy within 20 yards for 5% every 2 sec, for 10 sec. Kill it.
  - **Cinder Shield**: each wave one enemy wears a shield of 35% of its health and hits 30% harder while it holds; when
    it breaks it bursts (15% within 7 yards after 2 sec).
  - **Ashen Echo**: every 25 sec an Echo at the edge channels into an enemy for 8 sec; if it finishes, that enemy
    attacks and casts 15% faster and deals 25% more for 20 sec. Kill it, or stun, silence or fear it.
  - **Volatile Remains**: fallen enemies leave embers that explode 3 sec later (15% within 6 yards, six at a time) and
    burn where they lay.
  - **Shackling Chains**: every 25 sec two Heroes (two pairs in groups of 4 or more) are chained for 12 sec; over 12
    yards apart they burn 4% a second. Get together for 3 sec to break it (solo: stay near your point). Never active
    with Searing Brand.
  - **Burning Pursuit**: every 20 sec an enemy hunts a random Hero for 10 sec, 30% faster and 50% harder, leaving a
    trail of burning ground.
  - **Cracked Earth**: every 20 sec a ring of ground cracks; 5 sec later it erupts (20%) and freezes over, slowing
    anyone on it by 50% for 25 sec.
  - **Vengeful Flame**: when an enemy falls, every enemy within 15 yards deals 8% more for 20 sec (up to 10 times).
  - **Flamebound**: each wave two enemies are bound; within 10 yards of each other they deal 30% more and take half
    damage (15% more solo). Pull them apart.
- **Boss waves give you room**: before a boss, the next wave waits until the field is clear, then you get 20 seconds to
  prepare (the boss is named in advance).
- **The fallen rise after a boss**: clear a boss wave with anyone still standing and every fallen Hero comes back at the
  edge of the pit with half their health and mana, protected for 5 seconds (attacking ends it).
- **Records and checkpoints count cleared waves**: your best is the highest wave your group fully cleared, and beating a
  boss and clearing its wave unlocks that checkpoint for everyone in the run, fallen or not.
- **Tank priority**: when a wave starts, every enemy turns to the party's tank with a 50% threat lead (taunts
  and normal threat still work). With no tank, enemies go for the nearest player.
- **Thunderbomb's burst no longer leaves a big white square on the ground.**
- **Rune of Scarlet Benediction, redesigned** (Holy Paladin, Holy Priest, and some Preservation Evoker): Holy Shock,
  Power Word: Shield and Renew place a **Scarlet Echo** on their target (up to 4). Your next Holy Light, Flash of Light,
  Flash Heal or Greater Heal there heals them again for 50% and grants a **Benediction**; at 5, your next of those heals
  releases a **Crimson Burst** on up to 5 injured allies nearby (60% of it). Judgement Echoes your Beacon of Light's
  ally. New options include four Evoker abilities, each taking a base ability's place: **Verdant Embrace** (Binding
  Heal or Divine Favor: leap to an ally, heal and Echo them), **Reversion** (Renew: a heal over time that ticks twice
  below half health), **Dream Breath** (Prayer of Healing: a cone of healing that spends 5 Benediction to Echo
  everyone) and **Spiritbloom** (Greater Heal or Holy Light: a heal that splits to the 3 most injured nearby). Also
  **Temporal Anomaly** (a drifting bubble that shields and Echoes), **Stasis** (3 instant heals) and more, with the
  Evoker's own looks and icons. Scarlet Benediction's picks are cleared so you can choose again.
- **A smoother difficulty curve**: enemy health now grows gently and steadily with each wave (wave 15 about 1.6x a
  dungeon enemy's, wave 45 about 4.5x, wave 90 about 11.5x) instead of compounding 10% a wave, and waves no longer raise
  enemy damage. Each extra player adds 55% health.
- **Calmer pacing**: a wave every 75 seconds, or 10 seconds after you clear the field. Waves bring 3 to 12 enemies as
  they climb, plus one for every two extra players (20 at most).
- **Boss waves are a duel**: every 5th wave is one boss alone, and no new wave comes while it lives; you get 20 seconds
  after it falls. Bosses have 2x health and 1.1x damage early, rising to 2.5x and 1.2x from wave 45.
- **No more instant wipes from the cap**: the field holds 8 enemies plus 4 per player. Extra enemies wait as
  reinforcements and enter as room opens. If the field stays full for 30 seconds, **Pressure** builds: enemies deal 5%
  more damage, up to 20%. Get under the cap for 10 seconds and it's gone. The tracker shows Pressure and how many
  reinforcements are waiting.

## 2026-11-23: Card slots

### Stormreaver and the Stormbound Conduit, rebuilt

Both runes now play through their own kits, all the time. **Your picks for these two runes are cleared: choose
them again.**

- **Stormreaver**: your swings (Windfury's too) have a 20% chance to **reset Stormstrike** and make it free.
  Stormstrike makes your next Lava Lash within 8 sec deal **40% more**, and your **Flame Shock ticks can reset Lava
  Lash**. Lava Lash on an enemy you just Stormstruck **erupts** for 50% of your attack power on every enemy within 8
  yards. Your melee abilities always discharge Lightning Shield now; the Stormfront is an option.
- **New Stormreaver options**: **Thunderbomb** (Stormstrike becomes a thrown lightning bomb), **Magma Breaker** (Lava
  Lash becomes a fiery cone that spreads Flame Shock), Static Strikes, Echoing Strike, Overcharge, Molten Spread, Hot
  Hand, Cinder Echo, Tempo, Ride the Lightning (now 20% melee haste) and Maelstrom (resets give Maelstrom Weapon).
- **Stormbound Conduit** is a caster's rune, and a hybrid's through Maelstrom Weapon: Lightning Bolt and Chain
  Lightning **charge your Lightning Shield** (up to 9; an instant bolt adds 2), and **Earth Shock releases** every
  charge above 3 as **Fulmination**, scaling with your spell power or attack power, whichever is higher. Lightning
  Bolt arcs to a second enemy, and a full shield makes your next Earth Shock free.
- **New Conduit options**: **Ball Lightning** (Lightning Bolt becomes a slow orb that zaps enemies on its way, then
  bursts), **Storm Lance** (Earth Shock becomes a lance through every enemy in its line), Overload, Forked Conduit,
  Supercharge, Maelstrom Conduit, Static Field, Reflux, Shared Current (with Stormreaver), Galvanize, Charged Blades,
  Chain Fulmination, Thunderstorm Release, Overflow and Static Surge.
- **The replacements count as what they replace**: Thunderbomb, Magma Breaker, Ball Lightning and Storm Lance now get
  every talent, glyph and bonus that raises Stormstrike, Lava Lash, Lightning Bolt or Earth Shock (damage, critical
  strikes, Lightning Overload), and on their main target they trigger everything that reacts to those abilities (other
  runes and the runes' wildcard effects). Thunderbomb puts Stormstrike's Nature mark on everything it hits, and Magma
  Breaker gets Lava Lash's Flametongue bonus. Fulmination gets Earth Shock's bonuses too.
- **Thunderbomb has its own look**: a new icon, a lightning bomb you can see flying to its target, and a blue burst
  where it lands.

### Fireforged gear and a Firepit that marches through every dungeon

- **The Firepit's spoils are Fireforged gear, made for you**: each piece goes to one of your weakest slots and is
  always well above what you wear there (9 item levels or more), epic, with stats for your role: a caster never gets
  strength, a fighter never intellect, a tank gets tank stats.
- **Titanforged Fireforged**: a very rare roll doubles every stat on the piece. The whole run hears about it.
- **Deep runs drop crazy gear**: from wave 30 a piece may carry a famous proc or equip effect (Hand of Justice,
  Dragonspine Trophy, Thunderfury, Darkmoon Cards, Crusader, Berserking and more, chosen for your role); from wave 90
  it can carry two. Every spoil is certain to have one by wave 90 and two by wave 135.
- **The roster marches through every dungeon**: every 5 waves the enemies of a new dungeon pour in, from Ragefire
  Chasm through the Deadmines, Scholomance, Outland and Northrend to the Halls of Reflection (49 dungeons, 189 kinds of
  enemies). Healers stay capped: one a wave, two alive at most.

### Longer windows for Legendary Runes

- The windows you build up in last **10 seconds longer**: the Iron Bulwark (14 sec), Ursoc's Guard (16), the
  Thunderfield (16, 19 with Lingering Thunder), the Wellspring (18, 22 with Lasting Spring), Northwind (18), Sunlight
  and Moonlight (18, 22 with Long Twilight), Frozen Prey (16) and the Stormfront (16).
- **Iron Reckoning**: the Iron impact now hits **every enemy within 8 yards**, no target limit (it was 5 in a cone
  before you); Thunder Clap in the bulwark makes it reach 10 yards (Shaking Ground 12). **Wide Reckoning** now makes it
  deal 30% more to every enemy past its first. A Shield Slam that kills its target still releases the impact.

### Damage fixes

- **Your damage numbers are real now**: dungeons and the Firepit made monsters tougher by *dividing your damage*
  (so a 400 Stormstrike showed as 100 and damage meters lied). Monsters now get the extra health themselves: you deal
  and see your full damage, and their health bars are bigger to match. How fast things die is unchanged. (A Hero
  above the group's lowest level is still matched down to it, as level sync does.)

- **Molten Armor and other damage shields** were scaled as a monster's blow on you instead of your damage on them:
  in dungeons and the Firepit they hit far harder than everything you cast and topped your meter. They now scale
  like the rest of your damage.
- **The Firepit no longer buries you**: past 150 enemies alive, every enemy that could not spawn made all the others
  3% stronger, without end. A group that fell behind met enemies with ten times the health.
- **Overwhelmed**: the Firepit now holds at most 30 enemies plus 10 for each Hero (50 for a duo). Reach it and you are
  **Overwhelmed**: a warning, and a red 60 sec countdown on the wave tracker. Get back under the cap in time and it
  ends; if not, the Firepit kills the whole team.

### Firepit spoils, fairer

- **One great chest**: at the end of a run a single, big chest stands by the pit; every Hero opens it for their own
  spoils.
- **Spoils are earned by killing a 15th wave's boss**, and everyone still in the run gets a piece, standing or fallen
  (a duo partner who fell no longer goes without). Surviving into the next wave no longer counts.
- **Starting a run at a 15th wave** (a checkpoint) gives no spoils for that wave.
- **Fireforged item level follows your level**: at most your level + 30 for a 15th wave (3 more for each 15 waves
  deeper), so it no longer climbs on its own run after run; heirlooms count as gear of your level. Slots still below
  that are picked first (necks included).

### Fixes

- **Monster casters** no longer hit far harder than their swings: a non-boss monster's spell on you deals at most 3
  of its own swings (a tick at most 1). At level 15 in the Firepit they were hitting for 1,200-1,500 against 100.
- **Horn of Winter** now lasts 30 minutes, as its tooltip says.
- **After a prestige** the rune window opens on Rune I: left on Rune II, it showed a locked slot you could not leave
  until level 30.
- **Tundra Stalker** gives its own 3-15%: Magic Suppression's absorb bonus was being added to it.
- **Call of the Elements** (and Ancestors, Spirits) works without a totem bar: each empty slot drops your best totem
  of its element (Strength of Earth, Searing, Healing Stream, Windfury, or their alternatives).
- **The Stormbound Conduit has no Conductive mark any more**: Chain Lightning arcs 30% of its own hit, and your
  Lightning Shield, Earth Shock, Lava Lash, Starfire and Thunder Clap arc on any enemy, so it no longer fights the
  Stormreaver. Its options that laid Conductive now arc themselves (Branching Current, Flame Conductor) or simply
  deal more (Persistent Current: arcs 15% more; Icy Conductor: Frostbolt 15% more).

### Your damage up, runes rebalanced, sturdier gear

- **All your damage against monsters is 30% higher**: your abilities, your swings and your pet's.
- **Every Legendary Rune's own damage is twice what it was** (a first pass had it at 3.5 times, which drowned out
  everything else you do); **its healing and shields 3 times**. What a rune adds to your own abilities is unchanged.
- **Every piece of Emberforge gear has stamina now** (Leveling Scaled and Fireforged alike), the tank stat mixes the
  most (40% more stamina), and **every stat on them is 15% higher**. Gear you already have updates by itself.
- **Iron Reckoning, rebuilt for survival**: the Iron Bulwark absorbs **45% of your maximum health from every side**
  (it was 15%, from the front only); each enemy the impact hits **mends you for 6%** of your maximum health (30% at
  most); and **Shield Block comes round far sooner**: Shield Slam takes 4 sec off its cooldown, Revenge 2, Devastate 1.

### The Firepit spares your gear

- **No durability loss in the Firepit**: dying or getting hit there never wears your gear.

### No more chain crowd control from monsters

- **Diminishing returns now apply to monsters' crowd control on you.** Every stun, fear, sleep, silence, polymorph,
  horror and the like a monster lands shares one diminishing returns: full length, then half, then a quarter, then
  you are immune until 15 sec after the last one ended. Roots and disarms diminish on their own.
- **Resolve**: for 3 sec after a monster's crowd control on you ends, no other can land.
- A monster's crowd control lasts **6 sec at most**. Raid bosses' are unchanged.

### Echoing Thunder: a field you can see through

- The **Thunderfield** is now faint: its cracks, ring of lightning and bolts are about a third as opaque, its pulse
  barely there. The storm cloud over your head (March of the Storm, Stormheart) is gone; the lightning in your hands
  stays.

### Enemies have no resistances or immunities

- **Nothing resists you any more**: no partial resists, no "Resist" on your spells, and no enemy is immune to stuns,
  fears, roots, slows, silences, interrupts, taunts, knockbacks, disarms, bleeds or a school of magic, bosses
  included. Only an encounter's full invulnerability (a boss's untouchable phase) and immunities to one particular
  spell remain. A plain miss from a level gap still happens.

### The Firepit

- **A new endless wave arena** with a map of its own, from level 10. Queue from the **group finder**: its new
  **The Firepit** tab (beside Dungeons and Player vs. Player) shows the rules and rewards, your group, your best wave
  solo, as a duo, a trio and a group (hover one for its leaderboard), how much tougher your group size makes it, and
  where to start: wave 1, or any 5th wave everyone in your group has reached. Alone you go straight in; a group's leader queues and everyone
  gets an Accept prompt, then the whole group goes in from wherever they are (up to 10). The **Firepit Keeper**
  beside Silas Darkmoon in Stormwind and Orgrimmar opens it too.
- Waves come every **60 seconds** whether you are ready or not, and the ones you don't kill stay. Wave 1 is easy;
  every wave is **10% stronger** than the last, and every extra player makes them tougher and more numerous. Every
  5th wave is a **boss wave**: the boss alone (the Ring of Law's champions, then Blackrock Depths' own).
- **From wave 15 the bosses fight back**: **Molten Eruption** puts rings of flame under you that erupt 3 seconds
  later (step out!); from wave 30 a boss roots itself and gathers a **Searing Nova** (run away from it); from wave
  45 a boss **enrages** under 30% health. Every warning shows on the wave tracker.
- **Fewer Medics**: at most one Anvilrage Medic joins a wave, and never more than two are alive at once.
- **Starting from a later wave works**, and so does the group scaling: both were lost on the way in.
- **The Firepit has its own music**: *Pressure Point* plays while you're inside.
- You fight until everyone falls. A groupmate's battle resurrection can bring you back.
- Then everyone stands again, and each Hero gets **their own chest**: a piece of gear at your level for every 15 waves
  you lived through (epic from wave 45).
- **The Firepit is its own place**: the great arena of the Argent Tournament's coliseum, open to a burning red sky,
  lit warm and ember-orange with a smoky haze, its own loading screen and name. Each run lights it up: a fire pit in
  the middle, braziers along the walls, embers rising and lava at the gates. Arriving shows the Firepit's own title.
- **The Firepit is a dungeon like any other**: the dungeon finder's **eye** shows on your minimap while you're
  inside, and its menu's **Teleport out** takes you back to where you came in from (mid-run, you fall and the
  others fight on). Enemies now come in all around the arena floor's edge, never stuck behind its gates.
- **The wave tracker** sits on the right under the minimap: the wave, its time running out on a bar, enemies alive,
  Heroes standing, and the run's news (a boss coming in red, with a warning sound).
- **The recap** shows the run in big numbers (wave, time, kills, Heroes, enemy health), who stood out, and each
  Hero's peak wave, the enemies they faced, damage, healing, damage taken, kills, biggest hits, falls and more; the
  best in each column lit. `/firepit` shows it again.
- **Leaderboard**: the Keeper keeps your best wave, solo and in groups.

### Fix: rune damage behind you

- **Sanctified Paragon**'s aura now damages enemies all around you, not only those in front. The same fix reaches
  every rune's own strikes (splashes, pierces, pulses, impacts, damage over time): they no longer fail on enemies
  behind you.

### Cross-faction guilds

- Guilds take **both factions**: invite anyone, sign any guild charter, and guild chat reaches every member in a
  language they read.

### Class buffs last 30 minutes

- Every class buff now lasts **30 minutes**: Battle Shout, Commanding Shout, Horn of Winter, the Blessings, Earth
  and Lightning Shield, Water Shield, Thorns, Amplify and Dampen Magic, Shadow Protection, Unending Breath and the
  like (from 2 or 10 min). Buffs that already lasted 30 min (the Armors, Inner Fire, Fortitude, Arcane Intellect,
  Mark of the Wild, the Seals) are unchanged; the hour-long group buffs (Prayer of Fortitude, Gift of the Wild,
  Arcane Brilliance, Prayer of Spirit) are 30 min too, like the rest.

### Wildcard window: drag and link

- **Drag** a known ability from the Wildcard window (the ability grid, the Spells list, or a talent that teaches an
  ability) straight onto your action bars.
- **Shift-click** any ability or talent there to link it in chat: abilities at the rank you know, talents as talent
  links with your rank. Talents in the Talents list and under Your Talents link too.

### New Legendary Runes: Scarlet Benediction, the Evergrove, Iron Reckoning

- **Rune of Scarlet Benediction** (Healer; Renew, Flash Heal or Greater Heal): Renew plants a dormant Scarlet Bloom.
  Your Flash Heal or Greater Heal on that ally opens it: the most injured other ally within 10 yards is healed for
  80% of your spell power, or the Bloom's ally is shielded for 40% if no one is hurt. A Renew that has ticked 3 times
  makes it 30% stronger. Prayer of Healing opens up to 3 Blooms, Binding Heal one. Choices: Deep Bloom, Scarlet
  Garden, Bloodrose, Circling Bloom, Shielded Bloom; Patient Cultivation, Swift Blossom, Guided Petals, Choral Bloom,
  Mending Petals; Second Bloom, Sheltering Petals, Renewing Flower, Guardian Bloom, Binding Petals.
- **Rune of the Evergrove** (Healer; Rejuvenation): Rejuvenation stacks. Cast it again on the same ally for a Second,
  then a Third Rejuvenation, each healing as much as yours every 3 sec. It seeks: on an ally at full health, or one
  already at three, it grows on the most injured ally within 30 yards instead. Swiftmend heals 20% more for each
  extra Rejuvenation and leaves them; Wild Growth adds a stack to up to 2 allies. Choices: Deep Roots, Fourfold
  Grove, Regrowth's Root, Nourishing Grove, Thorned Grove; Wild Seeding, Gentle Seeking, Lifebound, Tranquil Grove,
  Swift Grove; Verdant Swiftmend, Overgrowth, Grove Shelter, Rooted Touch, Innervating Grove.
- **Rune of Iron Reckoning** (Tank; Shield Block, Shield Slam): Shield Block raises an Iron Bulwark in front of you
  for 4 sec, absorbing up to 15% of your maximum health. Shield Slam in that time releases an Iron impact: 20% of its
  hit plus half of what the bulwark absorbed (that part at most half your attack power), to up to 5 enemies in a
  cone. Revenge (20%), Thunder Clap (a full circle) and Devastate (15%) make it stronger. Choices: Crushing Reprisal,
  Wide Reckoning, Immovable, Shockwave Reckoning, Concussive Reckoning; Retaliation, Shaking Ground, Sundering Force,
  Vengeful Devastation, Rending Impact; Fortified Bulwark, Shielded Advance, Commanding Force, Last Bastion, Wall of
  Iron.

### The new runes: their own classes' abilities, and Howling North sped up

- **Howling North** is faster: Howling Blast now readies **2 blades** (Northwind lasts 8 sec), and **Obliterate or
  Frost Strike** on a marked enemy looses one: Obliterate's for **60%** of your attack power (was 45%), Frost
  Strike's for 35%. Blades come 1.5 sec apart (was 3).
- Their options use their own class's abilities now, and **their picks are cleared**: choose again.
  - **Howling North**: Chains of Ice (the frozen field, Frozen Ground), **Shattering Cold** (Hungering Cold),
    **Plaguewind** (Blood Plague), **Horn of the North** (Horn of Winter), **Decaying Ice** (Death and Decay),
    **Winter's Mending** (Death Strike); Glacial Flow works on your Frost Fever target.
  - **Trueshot**: **Venom Arrow** (Serpent Sting), **Concussive Pierce** (Concussive Shot), Silencing Shot powers the
    payload (Arcane Arrow, Arcane Calibration), **Mending Aim** (Mend Pet).
  - **Hungering Rift**: **Hellmaw** (Immolate), **Haunted Maw** (Haunt).
- **Damage bonuses**: rune hits that come from your attack power (or raw spell power) now grow with your damage
  bonuses of their school, as your spells do: the Frost blade with your Frost bonuses, Broadside with your Fire,
  the Stormfront with your Nature, and the same across the runes.

### New Legendary Runes: Hungering Rift, Howling North, Trueshot

- **Rune of the Hungering Rift** (Ranged DPS; Shadow Bolt, Corruption): Shadow Bolt on your Corruption target opens
  a Rift that lashes it every 2 sec for 25% of your spell power, 5% more for each of your damage over time effects on
  it. Drain Soul speeds it up; Shadow Bolt and Death Coil feed it. Choices: Devouring Maw, Many Tongues, Black Breath,
  Plague Maw, Moon-Eater; Haunting Rift, Open Wound, At Your Back, Painful Anchoring, Siphon Conduit; Lingering
  Torment, Last Gasp, Endless Appetite, Doom Echo, Necrotic Appetite.
- **Rune of Howling North** (Melee DPS; Howling Blast, Obliterate): Howling Blast marks up to 5 enemies with
  Northwind; your next Obliterate on one looses a Frost blade (45% of your attack power). Icy Touch, Frost Strike and
  Frostbolt add to it. Choices: Glacial Edge, Rimeblade, Winter's Reach, Flame of Winter, Marked North; Sharpened
  Wind, Frozen Ground, Winter's Return, Stormblade, Rending Ice; Northern Endurance, Icy Wound, Cold Recovery,
  Winter's Renewal, Glacial Flow.
- **Rune of Trueshot** (Ranged DPS; Aimed Shot): Aimed Shot becomes Trueshot, a 2 sec windup standing still for 45%
  more damage, piercing up to 4 enemies behind its target. Hunter's Mark, Multi-Shot and Arcane Blast add to it.
  Choices: Perfect Shot, Piercing Shot, Steady Aim, Flame Arrow, Frostpiercer; Marked Weakness, Wide Trajectory,
  Arcane Arrow, Arcane Calibration, Marked Ricochet; Quick Recovery, Hunter's Mobility, Follow-Up Shot, Steady
  Recovery, Renewed Aim.

### Legendary Runes: visual effects

- About 140 of the runes' hits, damage and healing over time, slows, marks and buffs that showed nothing now have a
  look, borrowed from Blizzard's own spells: Flame Shock, Corruption, Rupture, Moonfire and Chains of Ice for damage
  over time; Renew and Rejuvenation for healing over time; Fire Blast, Ice Lance, Mind Blast, Earth Shock, Holy
  Shock and Hemorrhage for hits; Hunter's Mark, Living Bomb and Stormstrike for marks; Sprint, Clearcasting and
  Sacred Shield for buffs.

### Extended Options: Wellspring, Echoing Thunder, Stormbound Conduit, Shattered Sun, Dawnbound Crusader

- The last five Legendary Runes are **redesigned** with their Extended Options: five choices in each slot. **Your
  picks for these five runes are cleared**: choose again.
- **Wellspring** (now needs Earth Shield too)
  - Chain Heal on your Earth Shield bearer lays a **Wellspring** on them (8 sec); your next Chain Heal reaching it
    releases 40% of that heal to another ally within 12.5 yards. Earth Shield's heal renews it; Riptide on the bearer
    makes the next release 20% stronger.
  - Choices: Flowing Waters, Lasting Spring, Widening Waters, Riptide Spring, Renewing Spring; Deep Current, Split
    Tributary, Concentrated Current, Tidal Surge, Guided Current; Tidal Shelter, Long Reach, Renewing Current, Jade
    Current, Shielded Spring.
- **Echoing Thunder**
  - Thunder Clap lays a **Thunderfield** (6 sec). Standing in it, Shield Slam releases a **Thunder Echo** in a cone
    toward its target: 42% of its damage to up to 5 enemies, once every 2 sec. **Revenge** in the field strengthens
    the next echo; **Earth Shock** on an enemy in it bursts.
  - Choices: Lingering Thunder, March of the Storm, Rolling Front, Stormheart, Consecrated Storm; Reverberating
    Impact, Focused Peal, Distant Rumble, Flame Echo, Frost Echo; Commanding Thunder, Sheltering Reverberation,
    Deafening Impact, Revenge of the Storm, Tidal Shield.
- **Stormbound Conduit** (now needs Chain Lightning too)
  - Lightning Bolt leaves **Conductive**; **Chain Lightning** on a Conductive enemy arcs 30% of that bolt to another.
    Lightning Shield retaliations and **Earth Shock** arc from Conductive enemies too. Lightning Bolt no longer arcs
    on its own.
  - Choices: Persistent Current, Branching Current, Live Wire, Icy Conductor, Flame Conductor; Forked Tempest, Closed
    Circuit, Faraday Field, Storm Lash, Starbound Circuit; Storm Within, Violent Reprisal, Distant Conductor, Storm's
    Eye, Shocking Surge. Live Wire and Storm Within can't be chosen together.
- **Shattered Sun** (now Fireball and Frostbolt)
  - **Fireball** embeds a Sunshard (up to 2 enemies); **Frostbolt** fractures it (45% of your spell power as
    Frostfire to the host, 25% around it) and breaks its core; your next Fireball on a **Broken Core** collapses it.
    **Ice Lance** on a Broken Core adds Frost damage; a fracture extends your **Flame Shock**.
  - Choices: Twin Suns, Orbiting Sun, Solar Anchor, Lunar Shard, Storm Shard; Splinterstorm, Solar Lance, Scalding
    Ground, Frozen Flash, Flame Burst; Implosion, Chain Reaction, Second Sunrise, Shattering Lance, Icy Shelter.
- **Dawnbound Crusader** (now needs Judgment too)
  - **Beacon of Light** becomes **Dawn Vow**: vow yourself or an ally. **Judgment** marks an enemy; Crusader Strike on
    it, or Holy Shock, sends a **Dawn Echo** from your vow (once every 3 sec) that heals the most injured ally near
    them. Your Doctrine changes what it does.
  - Choices: Mercy, Retribution, Communion, Earthen Oath, Crusader's Flame; Dawnwave, Sunburst, Sacred Ground,
    Frostfire Dawn, Chain of Grace; Steadfast, Passing the Torch, Shared Pilgrimage, Renewed Oath, Searing Vow.

### Black Covenant

- **Bind: Voidwalker** needs **Summon Voidwalker**: only a Hero who knows it gets Bind: Voidwalker (in its place on
  your bars), and forgetting it unbinds you.
- **Covenant Armor** now gives **50% more armor** (was 400% more armor from items). It is added on top of your other
  armor bonuses, never multiplying them, and follows your armor as it changes.
- Covenant Armor's **15% more maximum health** is back (the armor change had dropped it).

### Fixes

- The rune build's description no longer runs under the rune's medallion: it stays on one line (a little smaller
  when it is long).

### Legendary Runes: taught abilities replace yours

- Every ability a Legendary Rune teaches now **needs an ability you know and takes its place** on your bars, as
  Sabre Slash does with Sinister Strike. Without that ability, the rune's ability is not taught; learn it and it is.
  - **Duelist**: Arcane Shot becomes **Pistol Shot**, Rapid Fire becomes **Broadside**.
  - **Red Communion**: Death Strike becomes **Sanguine Recall**.
  - **Primal Worldwarden**: Stoneskin Totem becomes the **Worldheart Totem** (the rune now needs Stoneskin Totem),
    Totemic Recall becomes **Place Worldheart**.
  - **Black Covenant**: Shadow Ward becomes **Dark Intercession**.
  - **Challenge** (Red Communion, Primal Worldwarden) takes the place of your taunt: Taunt, Growl, Dark Command or
    Righteous Defense.

### Extended Options: Black Covenant, Wandering Mist, Wild Hunt

- Three more Legendary Runes get their **Extended Options** (from the updated compendium): five choices in each slot.
  A few old choices left or moved; **those picks are cleared**: choose again (listed below). Other picks keep their
  meaning.
- **Black Covenant**
  - New choices: **Blood Pact** (Blood Strike), **Earthen Pact** (Earth Shield), **Siphoning Ward**, **Unfettered
    Drain**, **Corrupted Drain** (Corruption), **Frostbound Siphon** (Icy Touch), **Judgment of the Void**
    (Judgment), **Blood Intercession** (Blood Boil).
  - Ravenous Siphon and Lashing Rhythm are gone (Siphon picks 2 and 3 cleared).
- **Wandering Mist**
  - A Wandering Mist on your **Renew** target heals 15% more.
  - New choices: **Gathering Mists**, **Renewing Mist** (Renew), **Tidal Mist** (Riptide), **Holy Thread** (Holy
    Shock), **Chain of Jade** (Chain Heal), **Rolling Mist**, **Renewing Breath** (Renew), **Earthen Cocoon** (Earth
    Shield). **Jade Shelter** moved to the Approach slot (30% of a Mist as a shield, once every 8 sec).
  - Lingering Mist and Deep Breath are gone (Mistflow pick 3 and Approach picks 2 and 3 cleared).
- **Wild Hunt**
  - Spectral Beasts deal 15% more to your **Hunter's Mark** target; **Arcane Shot** on a beast's target makes its
    next bite there deal 20% more.
  - The second slot is now **The Hunt**. New choices: **Marked Alpha** (Hunter's Mark), **Frostfang** (Icy Touch),
    **Fixed Prey**, **Arcane Hunt** (Arcane Shot), **Storm Hunt** (Lightning Bolt), **Marked Finale** (Hunter's
    Mark), **Healing Companion** (Mend Pet).
  - Unending Wrath is gone (its pick cleared).

### Extended Options: Sanctified Paragon, Stormreaver, Red Communion, Primal Worldwarden

- Four more Legendary Runes get their **Extended Options** (from the updated compendium): five choices in each slot.
  Your current picks keep their meaning.
- **Sanctified Paragon**
  - **Judgment** on an enemy in the aura adds half a tick of Holy damage; **Holy Shock** healing an ally in it heals
    another nearby; **Shield of Righteousness** on an enemy in it shields you.
  - New choices: **Consecrated Charge** (Charge), **Sanctuary March** (Divine Shield), **Radiant Judgment**
    (Judgment), **Healing Light** (Flash Heal), **Dawnward** (Holy Shock), **Paragon's Aegis** (Shield of
    Righteousness). Bastion of Faith and Weight of the Unworthy now work with any damaging Manifestation.
- **Stormreaver**
  - **Earth Shock** in the Stormfront makes its next pulse stronger; Thunderlash on your **Flame Shock** target makes
    it last longer.
  - New choices: **Stormhunter** (Hunter's Mark), **Frozen Front** (Frost Shock), **Stormhammer** (Shield Slam),
    **Flame Conductor** (Flame Shock), **Static Strike** (Lightning Bolt), **Warstorm** (Thunder Clap).
- **Red Communion**
  - Blood Strike on a linked enemy with your **Corruption** makes it last longer.
  - New choices: **Corrupt Communion** (Corruption), **Thorned Communion** (Mangle), **Rending Communion** (Rend),
    **Earthbound Blood** (Earth Shield), **Death's Recall** (Death Coil), **Holy Communion** (Holy Shock).
- **Primal Worldwarden**
  - New choices: **Bloodstone Command** (Blood Strike), **Judgment of the Elements** (Judgment), **Consecrated Heart**
    (Consecration), **Earthen Communion** (Earth Shield), **Thunderheart** (Thunder Clap), **Runic Renewal** (Death
    Coil).

### Extended Options: Whitefang, Ursoc's Champion

- Two more Legendary Runes are **redesigned** with their Extended Options: five choices in each slot. **Your picks
  for these two runes are cleared**: choose again.
- **Whitefang**
  - With your **Rake** on the enemy, the shatter also leaves **Frozen Wound** (25% of your attack power over 6 sec);
    **Ferocious Bite** on Frozen Wound deals its next tick at once. A **Frostbolt** hit on Frozen Prey makes its
    shatter deal 25% more and the mark last 2 sec longer.
  - Choices: Predator's Fang, Pack of Winter, Glacial Claws, Stormfang, Flamefang; Frozen Wound, Cold Blood,
    Predator's Chill, Marked Prey, Moonfrost; Swift Hunt, Winter's Recovery, Lingering Frost, Mending Fang, Clawing
    Cold.
- **Ursoc's Champion**
  - **Mangle** in the guard marks its target: the impact there also strikes up to 4 enemies near it. **Swipe** in the
    guard makes it last 1 sec longer. **Earth Shock** makes your next impact 15% stronger, half of it Nature.
  - Choices: Crushing Champion, Packbreaker, Unbroken Champion, Stoneguard, Thunderbear; Long Guard, Earthen Hide,
    Ursoc's Challenge, Rending Maul, Earthshock Roar; Defiant Roar, Restoring Force, Bear's Momentum, Lifebloom Hide,
    Shielding Roots. The slots are now Impact, Guard and Resolve.

### Extended Options: Splintered Crown, Duelist, Ember's Wrath

- Three more Legendary Runes get their **Extended Options**, each **redesigned** around the document: five new
  choices in each slot. **Your picks for these three runes are cleared**: choose again.
- **Splintered Crown**
  - **Ice Lance** looses 2 Icicles at its target, **Cone of Cold** one at each enemy it hits (up to 5), and
    **Blizzard** one every 2 sec of its channel. Every Icicle leaves **Frostbite** (6 sec): your Frostbolt and Ice
    Lance deal 8% more there.
  - Choices: Glacial Spear, Twin Fangs, Frozen Volley, Hailstorm Crown, Splintering Ice; Cold Snap, Brittle Impact,
    Gathering Blizzard, Frostfire Fracture, Runic Rime; Deep Freeze, Glacial Wound, Permafrost, Whiteout, Cold Front.
- **Duelist**
  - Opening Shot now comes every **third** Sabre Slash, and **Pistol Shot costs 10 Energy** (was 20; still 60% of
    your attack power). After a Pistol Shot, your next Sabre Slash deals 15% more and strikes a second enemy.
    **Eviscerate** with Opening Shot ready loads your next Pistol Shot; **Fire Blast** makes it explode. Broadside
    stays.
  - Choices: Heavy Caliber, Gunslinger, Scattershot, Flame Pistol, Storm Pistol; Powder and Steel, Between the Eyes,
    Loaded Powder, Marked Shot, Frozen Powder; Quick Draw, Cut and Run, Efficient Duelist, Healing Powder, Arcane
    Powder. Rapid Shots and the Cannon-Fire choices are gone.
- **Ember's Wrath**
  - **Shred** on your Cinder Wound adds Fire damage; **Ferocious Bite** makes it last longer; **Fire Blast** on your
    Flame Shock target spreads it.
  - Choices: Cinderclaw, Wildfire Claws, Living Flame, Flame Shock Claws, Frozen Embers; Ember Rush, Smoldering Bite,
    Firestorm Pounce, Phoenix Claws, Wildfire Swipe; Ashen Renewal, Flame-Tipped Claws, Phoenix Scar, Healing Flame,
    Burning Rake.

### Extended Options: Spectral Blade, Elune's Guardian, Hollow Congregation

- Three more Legendary Runes get their **Extended Options**: five choices in each slot.
- **Spectral Blade**
  - **Backstab** marks its target for 6 sec: your phantom spends the mark for 25% more damage (**Marked for Murder**
    now raises that to 40%). After the phantom strikes, your next **Sinister Strike** costs 10 less Energy. On your
    **Shadow Word: Pain** target, the phantom leaves Phantom Wound.
  - Quick Death is now **Fatal Opening** (it also makes your next builder 10 Energy cheaper); Patient Killer is now
    **Perfect Ambush**.
  - New choices: **Frost Phantom** (Icy Touch), **Flame Phantom** (Flame Shock), **Marked Execution** (Hunter's
    Mark), **Corrupted Blade** (Corruption), **Restoring Phantom** (Renew), **Bleeding Follow-Through** (Rend).
- **Elune's Guardian**
  - Owls dive for **37.5%** of the Starfire's damage (was 30%) and lay **Moonlit Prey**: your **Wrath** on it calls
    the owl back for a Nature strike. Dives extend your **Moonfire**, and deal 20% more to your **Hunter's Mark**
    target.
  - Watchful Flight is now **Lunar Flock**. **Twilight Hunt** now comes from the return strike.
  - New choices: **Sentinel of the Hunt**, **Frostfeather**, **Lunar Guidance** (replaces Moonlit Pursuit: if you had
    it, choose again), **Command the Hunt**, **Sun and Moon**, **Hunter's Pursuit**, **Winter's Blessing**.
- **Hollow Congregation** (redesigned)
  - Echoes deal 5% more for each of your damage over time effects on their target (up to 5). A barrage ending on
    your **Shadow Word: Pain** target leaves a patch; one bolt of each barrage also strikes another of your
    **Corruption** targets.
  - New first slot (where the echoes stand): **Following Shadows**, **Haunted Ground**, **Possession**, **Plague
    Sermon**, **Moonlit Congregation**. New third slot: **Last Word**, **Procession**, **Silent Witness**, **Feeding
    the Void**, **Renewed Witness**. The middle slot gains **Devouring Command** and **Frostbound Sermon**.
  - Gathering, Lasting Echoes, Fervor, Shadow Mend and Swift Command are gone: **your first and third picks for this
    rune are cleared**, choose again.

### Fixes

- **Phoenix Wake's phoenix** was a totem: it now flies as the phoenix again. (The Primal Worldwarden's totem had taken
  its place.)

### Commands

- **.emberspark** works for everyone: on its own it shows your account's Emberspark; with an amount it adds that much
  to your own account. Only GMs can use it on another player. (**.unbindrune** already worked for everyone, on
  yourself.)

### Extended Options: Arcane Mind, Phoenix Wake, Astral Horizon, Guiding Light

- Four more Legendary Runes get their **Extended Options**: five choices in each slot. Your current picks keep their
  meaning.
- **Arcane Mind**
  - **Arcane Barrage** spends up to 2 Insight: 15% more damage for each, and one other enemy within 8 yards hit for
    30% of it for each.
  - Finishing an empowered **Arcane Missiles** makes your next **Arcane Blast** within 6 sec instant.
  - **Lightning Bolt** grants 1 Insight, once every 8 sec.
  - New choices: **Storm Conduit** (Lightning Bolt), **Starfall Equation** (Starfire), **Missile Shards**
    (Frostbolt), **Arcane Charge** (Arcane Explosion), **Evocative Mind** (Evocation), **Shocking Clarity**
    (Lightning Shield).
- **Phoenix Wake**
  - The phoenix strikes its target for **55%** of the Pyroblast's damage (was 50%) and burns it for 30% of your
    spell power over 6 sec (**Phoenix Burn**). Pyroblast deals 15% more to a target with your Phoenix Burn.
  - **Flame Shock**: crossing your Flame Shock target, the phoenix erupts for 20% of your spell power on up to 3
    enemies.
  - New choices: **Flamekeeper** (Flame Shock), **Lava Flock** (Lava Burst), **Blazing Path** (Flamestrike), **Hot
    Pursuit** (Scorch), **Wildfire Return** (Flame Shock), **Emberguard** (Fire Ward).
- **Astral Horizon**
  - The Orb strikes your target for **two bolts** as it is set loose.
  - **Arcane Blast** on the Orb's target makes its next bolt deal 35% more; **Arcane Explosion** near the Orb pulses
    for a bolt on up to 5 enemies (once every 4 sec); **Starfire** on its target makes the next bolt hit one more
    enemy for half.
  - New choices: **Orbital Lightning** (Lightning Bolt), **Starward Satellite** (Moonfire), **Shattering Orbit**
    (Frost Nova), **Distant Spark** (Arcane Shot), **Evoked Remnant** (Evocation), **Astral Shelter** (Power Word:
    Shield).
- **Guiding Light**
  - The star now heals for a full Prayer of Mending (two pulses) when it arrives (was 75%).
  - **Renew**: leaving your Renew target, the star leaves a trail healing it every 2 sec for 6 sec. **Greater
    Heal**: moving the star shields its new bearer. **Earth Shield**: arriving on your Earth Shield target, the star
    also heals one injured ally nearby.
  - New choices: **Earthen Star** (Earth Shield), **Moonlit Star** (Rejuvenation), **Chain Guidance** (Chain Heal),
    **Holy Passage** (Holy Shock), **Tidal Farewell** (Riptide), **Renewed Farewell** (Renew).

### Astral Convergence: Extended Options

- **Astral Convergence** is the first Legendary Rune with its **Extended Options**: each of its three slots now has
  **five** choices (two rows in the build view). Your current picks keep their meaning.
- **Its core now scales with spell power**: the collision deals **80% of your Arcane spell power** and the flare
  **40% of your Nature spell power** (never less than your Starfire's own damage while your gear is light). The flare
  now leaves **fresh Sunlight**, so the cycle keeps going.
- **Ability interactions** (always on, with the ability):
  - **Moonfire**: a collision on your Moonfire target also hits one other enemy within 8 yards for 40%.
  - **Insect Swarm**: each flare on its target extends it by 2 sec, up to 6 sec per cast.
  - **Lightning Bolt**: on Moonlight, it flares for 75% without leaving Sunlight, once every 6 sec per enemy.
- **New choices**:
  - Collision: **Flame Eclipse** (Flame Shock: a collision on your Flame Shock target adds 25% of your Fire spell
    power) and **Frozen Eclipse** (Frostbolt: a hit on your Sunlight target makes the next collision 25% stronger).
  - Alignment: **Tidal Flare** (Lightning Bolt: its flare also hits one other enemy for half) and **Twin Moons**
    (Moonfire: a collision spreads your Moonfire to one other enemy within 8 yards, once every 8 sec).
  - Flare: **Insect Renewal** (Insect Swarm: the next Wrath casts 15% faster) and **Astral Ward** (Barkskin: a flare
    while it is up shields you for 40% of your spell power, once every 12 sec).
- **Astral Rupture**: a flare on the rupture's target deals its next tick at once. **Eventide** now deals 10% of
  your spell power each second.

### Cat and Bear Form

- In **Cat Form** you can use your **Energy** abilities from every class (a Rogue's Sinister Strike, a Monk's
  strikes...), and in **Bear** or **Dire Bear Form** your **Rage** abilities (a Warrior's Heroic Strike and Execute, a
  Death Knight's). They still work out of form, as before.

### Wildcard rolls

- Abilities whose spell shows no damage, healing or threat no longer go to every role: Execute, Bloodrage,
  Demoralizing Shout and the like (Rage, Warrior) go to Melee and Tank; the Rogue's and anything spending Energy to
  Melee; Desperate Prayer and other heals on yourself to Healer and Ranged. Buffs and utility of the casters still
  suit everyone.
- **Healers roll heals**: 7 rolls in 10 of a Healer's are a healing ability (while any is left to learn) and 7 talent
  rolls in 10 a healing talent (healing stats, all healing, or one improving a heal you know); the rest are anything
  a Healer takes, as before.
- **Hunters are Ranged**: the Hunter's shots, stings, aspects, traps and cooldowns (Rapid Fire, Readiness,
  Concussive Shot...) and ranged attack power talents roll for the **Ranged** role, not Melee. The Hunter's melee
  strikes (Raptor Strike, Mongoose Bite, Wing Clip, Counterattack) stay Melee.
- Talents that improve one ability need it: Improved Hamstring (Hamstring), Improved Kick (Kick), Desolation (Blood
  Strike), Master of Deception and Master of Subtlety (Stealth), Spirit Bond (a pet), Feral Swiftness and Survival
  Instincts (Cat or Bear Form), Tactical Mastery (Defensive Stance), Shatter (a frost spell), Ignite (a fire spell),
  Ancestral Healing (a shaman heal). Talents the game triggers only from certain spells need one of those spells.
- Fire Nova needs a fire totem, and Savage Roar needs Cat Form.
- Survival Instincts is a talent (a Talent Card), and Cleanse Spirit an ability (a Skill Card, for Healers).

### Legendary Rune panel

- **A new look**, from the redesign's mockups:
  - **Recommended for you**: up to three runes as gold-ringed medallions, each with its name, roles, what it does and
    **Preview rune**; **Browse all runes** below.
  - **Browse legendary runes**: a search by name, ability or keyword, **All / Damage / Healing / Tank**, a **Usable
    now** switch, and every rune in a list with where it stands (Usable now, Requires ..., Your cards bring ...),
    **Preview** and **Choose** (or **Learn Available**).
  - **The rune's build**: its medallion with its three slots around it (a slot opens once the one before has its
    modifier), **Choose your ...** and the slot's three modifiers. Click one to select it, then **Confirm modifier**.
    A preview ends with **Choose this rune**, and the modifiers you tried come with it.
- Fixed: long words in the rune panel were cut off: a modifier's description ran past its column (the columns now
  grow to the longest, their words a little smaller when they must), and Browse cut each rune's description to one
  line with "..." (now two lines).
- Fixed: **tooltips stopped working** after the rune panel had been open (until a /reload). The panel now has its
  own tooltip and its own questions, and leaves the game's alone.
- Legendary Runes can be seen and bound **from level 1** (/runes or the rune button). The panel only opens by itself
  from level 5, while you haven't chosen one.
- Fixed: the rune panel's Lua error ("attempt to index global 'alone'") every frame while it was open.
- The rune panel **hides the rest of the interface** while it is open, and opens only out of combat (asked for in a
  fight, it opens when the fight ends; a fight starting closes it). Escape or Alt+Z closes it.
- With nothing to suggest, it opens straight to the **search**.
- Its suggestions count the **Skill Cards you have slotted** too: a rune your cards will complete is suggested, and
  says "Your cards bring ..." for what they will give you.
- **Unlearn** a bound rune in the panel **until level 8**, and choose another.
- **Learn Available**: while none of the runes is usable, a rune whose abilities you can get shows Learn Available.
  It learns each ability you can learn now with your kit picks, and slots the Skill Card of each you can't yet. Before
  anything changes it lists what it will do and, in red, what it replaces (an ability in your kit, a card in a slot).
  It works until level 8, when your abilities and cards lock.

### Eyes of Unlearning

- **Leveling Eyes you hadn't claimed are kept when you prestige**: claim them at Silas Darkmoon afterwards, with the
  new ones. (Eyes lost to a prestige before this patch can't be restored.)
- The Specializations page shows its card slots as an even row: each card's icon in its rarity's color, its Golden
  Card in the corner, and the level it comes at beneath.

### Card slots

- Each specialization has **8 card slots**. A slot holds one of your cards (a Skill or Talent Card) and one Golden
  Card.
- On Silas Darkmoon's Specializations page, **Edit Cards** opens the card editor: your 8 slots above every card you
  own, with Abilities and Talents side by side and one search bar for both. The Golden tab shows your Golden Cards.
- Click a slot to choose it, then click a card to put it there; the next empty slot is chosen for you. Right-click a
  slot to empty it. A card is in one slot at a time: slot it again and it moves.
- **Your slotted cards are your level-ups.** Every card shows the level it unlocks at. Each level-up that gives an
  ability (levels 9, 11, 13...) gives your next slotted Skill Card unlocked by then instead of a random one, and each
  one that gives a talent (8, 10, 12...) your next Talent Card. Several unlocked at once come one after another: three
  Skill Cards unlocked at 9 arrive at 9, 11 and 13. Golden Cards count too. Each slot shows the level its card comes
  at.
- Cards **lock at level 8**: from then they can't be swapped until you prestige. A specialization you haven't built
  yet stays open until the prestige that builds it.
- An ability that needs a form, stance or pet you don't have yet waits until you do.
- Each specialization keeps its own cards, and they stay when you prestige.
- The card editor's new look: each slot shows its card's icon and name and the level it comes at, its Golden Card a
  gold badge on the icon's corner with its level and name beneath; the lists show rarity as gems and the unlock level
  beside each card, with scroll bars, and sort by rarity or by level.
- **Search by what a card does**: the search bar (the editor's and the Cards tab's) looks through each card's text
  too. Every word you type must be in it, in any order: "% spell haste", "shadow damage", "stun", "heal over time". Put
  a phrase in quotes to find it exactly.
- **Filters** in the card editor: Skill Cards by **Role** (Melee, Ranged, Healer, Tank, or Utility for those every role
  uses) and by **School** (Physical, Holy, Fire, Nature, Frost, Shadow, Arcane), and both lists by **Rarity**. The
  lists count what is shown ("37 of 443").

## 2026-11-19: The Duelist's Cannon-Fire

- Rune of the Duelist: **Rapid Shots** replaces Piercing Round. Each combo point your finishing moves spend has a
  10% chance to reset Pistol Shot's cooldown and ready Opening Shot; your next Pistol Shot within 10 sec then grants
  50 Energy instead of costing it.
- The third slot, Footwork, is now **Cannon-Fire**, with Broadside modifiers: Heavy Cannonade (Broadside's blasts
  deal 40% more damage), Full Broadside (a fourth blast) and Quick Reload (each combo point your finishing moves
  spend takes 1 sec off Broadside's cooldown). Advance, Disengaging Shot and Press the Advantage are gone; a choice
  in that slot carries over to the new modifier in its place.
- The Fencer build is now The Quickdraw: Serrated Edge, Rapid Shots and Quick Reload.

### ElvUI

- Heroes playing with ElvUI see all their resources: Rage and Energy bars and the six runes under ElvUI's player
  frame, in ElvUI's look (move them with /moveui, "Hero Resources"), and their combo points on ElvUI's target
  frame combo bar.
- ElvUI's config (/ec) has an Emberforge page: the Hero Resources bars (width, heights, spacing, text and its size,
  which resources show), the target frame's combo bar (detach it to move it on its own), and combo points on the
  target's nameplate. Move frames opens ElvUI's movers.

### Dungeon loot

- Dungeons drop **their own items at your level** again: a dungeon's blues and epics (Vendetta, Butcher's Cleaver...)
  drop as that same item made for the party's level (its lowest Hero's), up or down, its stats, armor and damage
  scaled to it. They are 15 item levels above what that level's gear is (a level 20's dungeon piece: item level
  40). Only the world's random greens that also drop in dungeons still become Ember gear. Bonuses an item
  gives through an effect (spell power, hit, procs) keep their amounts.

### Dungeon bosses

- Bosses no longer take less damage from Heroes: their extra health (4.5 times) is gone, and they show their real
  health.
- Every dungeon boss kill gives 75% of your level's experience, whichever boss: some gave a level's worth, others
  barely a trash pack's. Optional bosses count too.
- Bosses (and what they summon) deal 30% more damage to tanks and 15% less to everyone else. A boss mechanic one
  player deals to those around them (a pulse from a tank's debuff) always deals the reduced amount.

### Tuning

- Rune of the Duelist: Broadside's blasts now deal 30% of your attack power plus 5% per combo point each (55% at
  five, was 150%). Its tooltip shows each combo point's exact damage.
- Flamestrike deals 15% more damage (its blast and its burning ground).
- Every Feral ability (Cat and Bear: Shred, Mangle, Rake, Rip, Ferocious Bite, Swipe, Maul, Lacerate...) deals 50%
  more damage, on top of its earlier 25%.
- Spells a Hero has below their level (Greater Heal, Mind Blast, Consecration, Stormstrike and every other ability
  Wildcard gives from level 1) are scaled to the Hero's level: (level + 2) / (spell level + 2) of their damage and
  healing. A level 10 Hero's Greater Heal (a level 40 spell) heals 29% of its tooltip, a level 30's 76%; from the
  spell's own level, all of it.

### Fixes

- Smoldering Adventurer's Caches fill your hands for your role: a Tank gets a one-hand weapon and a shield, a Melee
  Hero a weapon in each hand (none in the off hand without dual wielding), a Ranged Hero an off-hand book, a Healer
  a book or a shield. Tanks rarely got shields (off-hand weapons and two-handers scored as well) and Melee Heroes
  often did.
- Riding needs no level past 60: Artisan Riding and Cold Weather Flying, epic flying mounts and every other mount or
  riding item that asked for 68 to 80 now ask for 60 (their riding skill still applies).
- Dungeon bosses always drop at least one piece of gear (their own items first). World gear that would become an
  Ember piece in a dungeon does so far less often (30% of the time; otherwise it does not drop).
- Bosses deal 2.25 times their damage to tanks (125% more; it was 30% more).
- Rune of Red Communion: Blood Boil costs 20 Rage and has a 6 sec cooldown instead of its Blood rune. While the
  rune is bound, your Blood Boil buttons become the rune's own Blood Boil, so it no longer says "Not enough runes".
- Rune of the Black Covenant: Voidforged Plate now gives 2,500 armor at level 60 (a share of it at lower levels) on
  top of Covenant Armor, instead of raising its armor from items to 500%.
- Blood Boil no longer needs Icy Touch or Plague Strike to be offered by Wildcard.
- You can heal (and buff) groupmates of the other faction in dungeons and raids: inside an instance, a mixed group
  wears its leader's faction, so the game sees friends. Outside you are your own faction again.
- Healing between Heroes of different levels in a dungeon works the right way round: a heal on a higher-level Hero
  is made larger for their bigger health, not smaller (the game handed every direct heal's healer and target the
  wrong way round to the scaling).
- Creatures notice you from 30% less far.
- The Legendary Rune window's modifier cards show only the modifier's name, without the small icon beside it.
- Orc Heroes have Blood Fury (attack power and spell power), and Night Elf Heroes Elusiveness: the game kept them
  from both, since it treats Heroes as Paladins.

### Tank Legendary Runes

Three new Legendary Runes for tanks, from the Tank Collection. Each also stops NPC attacks from critically striking
you; Red Communion and the Primal Worldwarden also teach Challenge, a free 30-yard taunt (8 sec cooldown, off the
global cooldown).

- **Rune of Red Communion** (Blood Boil): Blood Boil links up to 5 enemies it hits to you for 10 sec. Blood Strike on
  a linked enemy heals you (1.5% of your maximum health, more for each other link) and pulses Shadow damage to the
  rest. Sanguine Recall strikes every link and shields you. Modifiers: Sovereign Bond, Bloodbound Court, Long Veins;
  Crimson Feast, Arterial Echo, Shared Weakness; Coagulated Throne, Rapid Recall, Blood for Blood.
- **Rune of the Primal Worldwarden** (Earth, Flame or Frost Shock): a Worldheart Totem follows you and, with a shield
  on, gives you Worldguard (8% less damage taken, 200% more threat). Earth Shock commands an absorb, Flame Shock a Fire
  burst around the totem, Frost Shock a slow that weakens enemies; Stormstrike repeats your last command, Lava Lash
  draws a magma line to the totem, and Place Worldheart anchors it. Modifiers: Earthen Command, Flame Dominion,
  Winter Command; Deepstone Heart, Wide Communion, Striding Heart; Resonant Strikes, Molten Causeway, Stoneblood Lash.
- **Rune of the Black Covenant** (Summon Voidwalker and Searing Pain): Summon Voidwalker becomes **Bind:
  Voidwalker**, which binds a Voidwalker to you as Covenant Armor (more armor, health and threat, less damage taken,
  and a Voidwalker's purple shadow about you). While bound, Searing Pain becomes **Covenant Lash** (an instant lash
  for 100% of your spell power as Shadowflame damage, with extra threat; 8% of base mana) and, if you know Drain Life,
  Drain Life becomes **Soul Siphon** (a channel you can move in that heals you; 15 sec cooldown). Dark Intercession is
  your defensive, and your Curses of Weakness and Tongues weaken their victims' hits on you. Your taunt comes from
  Wildcard. Modifiers: Voidforged Plate, Nether Insulation, Hungry Covenant; Deep Extraction (more Siphon healing),
  Ravenous Siphon (more Siphon damage), Lashing Rhythm (each Covenant Lash takes 1 sec off Soul Siphon); Guardian
  Manifest, Legion's Rebuke, Frequent Petition.
- The Worldheart Totem and Place Worldheart are in the Shaman tab of the spellbook, Sanguine Recall in the Death
  Knight's, the Black Covenant's abilities in the Warlock's.

### Graphics engine

- The engine now works on AMD and Intel graphics cards, not only NVIDIA: its passes drew nothing, or garbage, there.
- The engine turns the game's anti-aliasing (Multisampling) off: with it on, the water and the atmosphere could not
  run (the engine cannot read a multisampled depth buffer). The engine panel (Home) can keep it, without them.
- The scene's lamps are calmer and steady: they no longer flicker or jump as the camera moves, a roof or wall lit by
  the moon or a lamp no longer glows as if it were a lamp itself, and lamps light their surroundings more softly
  (never blinding, however many or near). Lamps leaving the screen fade out instead of popping.

### Talent glyphs

- A talent's glyph is now part of the talent: knowing Vigor gives Glyph of Vigor's 10 extra maximum Energy, Aimed
  Shot has Glyph of Aimed Shot's shorter cooldown, and so on for 75 talents of every class. Their tooltips say so.
  Glyphs that trade something away (Insect Swarm, Avenger's Shield, Blast Wave, Thunderstorm, Typhoon) are left out.

### Fixes

- Combo points no longer vanish a few seconds after an enemy dodges. A dodge readied Overpower by granting a combo
  point and then cleared all of them; it now readies Overpower on its own, and Overpower no longer spends combo
  points.
- Rune of the Shattered Sun: a Frostbolt (or any frost spell) that kills a target holding Sunshards still shatters
  them.
- Rune of the Shattered Sun, Spreading Sun: a Fireball or Pyroblast that kills its target still spreads Sunshards to
  2 enemies nearby.

## 2026-11-16: Legendary Rune balance and bug fixes

### Three new Legendary Runes

- Rune of Elune's Guardian (Starfire, Ranged): every Starfire that hits calls a lunar owl. A second later it dives
  on the same enemy for 30% of the Starfire's damage. Up to 3 wait at once.
- Rune of Astral Convergence (Wrath and Starfire, Ranged): Wrath leaves Sunlight on its target. Starfire on it
  collides for 40% of its damage and leaves Moonlight; your next Wrath on that flares for 80% of its damage.
- Elune's Guardian's Lunar Wound now deals damage: as much again as the owl's strike, over 6 sec. The runes'
  debuffs (Lunar Wound, Sunlight, Moonlight and the rest) can no longer miss or be resisted.
- Rune of Ursoc's Champion (Bear Form, Barkskin and Maul, Tank): Barkskin in Bear Form raises Ursoc's Guard, an
  absorb of 30% of your maximum health for 6 sec, and comes back 30 sec sooner; each Maul in Bear Form brings it
  back 3 sec sooner still. Maul releases the guard as a blow in front of you: 75% of your attack power plus all the
  guard absorbed (up to 250% of your attack power more).
- Each has three slots of three options, like the others.

### The Duelist looks and sounds new

- Sabre Slash's hit is new: a gold slash flashing across the target, a spray of sparks through it and a soft glow,
  with its own slash sound. The first effect made in the Emberforge Effect Suite.
- Broadside fires cannonballs: each blast lobs one at every enemy it hits, bursting in rings of fire with smoke,
  sparks and a scorch on the ground, and a cannon's boom.

### Two feral Legendary Runes

- Rune of Ember's Wrath (Cat Form, Fire Blast, Rake or Rip, Melee): your own Fire Blast works in Cat Form, at its
  own mana cost and cooldown. On an enemy bleeding from your own Rake or Rip it ignites Cinder Wound: 150% of your
  attack power plus 100% of your spell power as Fire damage over 6 sec.
- Rune of Whitefang (Cat Form, Icy Touch, Shred or Mangle, Melee): your own Icy Touch, in Cat Form too (its Frost
  rune and Frost Fever as ever), lays Frozen Prey; your next Shred or Mangle on that enemy shatters it for 150% of
  your attack power as Frost damage.
- Flame Shock (Ember's Wrath) and Frost Shock (Whitefang) work in Cat Form too, and empower your next Claw or Swipe
  within 10 sec. Flame Shock: Claw becomes Blazing Strike (its hit again on a second enemy, and both bleed: a bleed
  Fire Blast ignites); Swipe becomes Fiery Explosion (Fire damage to up to 8 enemies around you, each left burning
  with half a Cinder Wound). Frost Shock: Claw becomes Frostfang Strike (a second enemy, both frostbitten and
  slowed); Swipe becomes Glacial Burst (Frost damage to up to 8 enemies, slowed 50%, every Frozen Prey among them
  shattered).
- Blazing Bleed burns: flames stream from the bleeding enemy for as long as it lasts.
- Fiery Explosion and Glacial Burst look new: flames (or frost) burst on every enemy the empowered Swipe hits, and
  sparks fly from the cat, with an impact sound.
- The spells these runes reach into say so on their tooltips: Flame Shock, Fire Blast, Claw, Swipe, Rake and Rip
  with Ember's Wrath bound; Frost Shock, Icy Touch, Claw, Swipe, Shred and Mangle with Whitefang.
- With either rune bound, your Cat Form takes a new look: a Flame Cat wreathed in fire (Ember's Wrath) or an Ice
  Cat with frost wisps (Whitefang).
- Each has three slots of three options, like the others.

### Caster balance

- Ranged and Healer's spell haste is 60% (was 110%): cast times are 37.5% shorter than usual instead of 52% (a 3 sec
  Fireball casts in 1.9 sec).
- Mana costs are a little higher: 35% of the usual (was 30%).

### Fixes

- The training dummies in the starting zones can no longer be pushed around by knockbacks.
- Hunter abilities and Auto Shot work again with a bow, gun or crossbow: they failed with "no ammo". The arrows or
  bullets of your level now sit in your ammo slot (a stack in your bags) and never run out.

### Two more Legendary Runes

- Rune of the Duelist (Sinister Strike, Melee): Sinister Strike becomes Sabre Slash (its own icon and slash; your
  Sinister Strike buttons change to it). Every second Sabre Slash that hits readies Opening Shot for Pistol Shot (20
  Energy, 6 sec cooldown, 20 yards): a conjured pistol shot for 60% of your attack power and a combo point, no ranged
  weapon needed. Broadside, a finishing move (35 Energy, 20 sec cooldown): three exploding pistol blasts, each 30%
  of your attack power per combo point to the target and up to 7 enemies around it. All three are in the Rogue tab
  of your spellbook.
- Rune of the Stormreaver (Stormstrike, Lava Lash and Lightning Shield, Melee): Stormstrike raises a Stormfront
  around you for 6 sec that strikes up to 5 enemies every 2 sec for 25% of your attack power. In it, Lava Lash
  becomes Thunderlash (60% of your attack power more, arcing to 2 more enemies), and your melee abilities discharge
  Lightning Shield once a second without using its charges.

### Rune of Astral Horizon

- The Orb flies to its target much faster, then slows to a drift once it reaches an enemy (whatever the options).
- It hovers above the ground instead of sinking into it, and looks 25% bigger.
- Stronger options:
  - Wandering Star: the enemies it passes through take 2 bolts' damage, up from 1.
  - Event Horizon: bolts deal 50% more, up from 20%.
  - Satellite: lasts 8 sec (up from 6) and reaches 15 yards (up from 12).
  - Astral Focus: bolts on the Orb's target deal 60% more, up from 40%.
  - Constellation: 75% of the bolt to the others, up from 50%.
  - Prismatic Lance: 80% of the bolt, up from 60%.
  - Supernova: 6 bolts' damage, up from 4.
  - Dying Light: 3 bolts' damage each, up from 2.
  - Astral Remnant: strikes every second, up from every 2.

### A second Legendary Rune

- From level 30, every specialization gets a second Legendary Rune, at full power with its own three options. The
  rune panel's medallion is split between your two runes: click a half to see that rune. The panel opens on your
  second rune when you reach 30.
- The two runes can't be the same rune. `.unbindrune 1` or `.unbindrune 2` lets go of one; `.unbindrune` of both.

### Five new Legendary Runes

- Rune of Arcane Mind (Arcane Blast and Arcane Missiles): Arcane Blast builds Arcane Insight. At 4, your next Arcane
  Missiles is free and fires 5 Insight missiles with it, each 40% of a missile's damage.
- Rune of the Splintered Crown (Frostbolt): every Frostbolt that hits forms an Icicle above you; a second later it
  strikes the same enemy for 30% of the Frostbolt's damage. Up to 5 wait at once.
- Rune of Phoenix Wake (Pyroblast and Fire Blast): Pyroblast leaves a Phoenix Ember on its target. Fire Blast on it
  calls a phoenix that dives from above you onto it, burning the enemies under its path, and strikes it for 50% of
  the Pyroblast's damage.
- Rune of Astral Horizon (Arcane Barrage): Arcane Barrage sets an Arcane Orb loose (every 12 sec at most). For 6
  sec it drifts on and fires a bolt every second for 20% of the Barrage's damage.
- Rune of Guiding Light (Prayer of Mending, healers): Prayer of Mending places a Guiding Star that heals its bearer
  every 2 sec for 12 sec; Flash Heal or Greater Heal on another ally sends it there.
- Each has three slots of three options, like the others.
- Their looks: modern WoW's Icicles for the Splintered Crown, the Arcane Orb for Astral Horizon, and the Phoenix
  Flames phoenix. The Icicles and the phoenix both launch from above you down to their target.

### Legendary Runes balance

- Rune of Echoing Thunder: Thunder Echo deals 40% more damage (42% of Shield Slam's damage, up from 30%).
- Rune of the Unbroken Onslaught: the wake deals 60% more damage (96% of a weapon swing, up from 60%; its bleed and
  Aftershock grow with it).
  - Overpowering Echo (redesigned): the wake rips open twice, once for each of your next two melee abilities.
  - Battlefield Claim (redesigned): enemies the wake hits are claimed for 8 sec, slowed by 30% and taking 10% more
    damage from you.
  - New look for the Weapon Wake: a burning red fissure on the ground, and a flashier rip (a crossed slash, steel
    shards, blood and a shockwave).
- Rune of the Spectral Blade: the phantom strikes for 200% of Eviscerate's damage (up from 50%), and each phantom
  strike makes your Energy regenerate 100% faster for 4 sec (Phantom Rush).
- Every Legendary Rune option now says exactly what it does, with its numbers.
- New looks for Echoing Thunder, the Shattered Sun and the Spectral Blade, made from the game's own spell effects:
  a storm cloud over a charged warrior, Living Bomb's burning Sunshards and explosion, Flamestrike's burning ground,
  and a real Phantom Assassin: your shadowy double steps out of the shadows behind your target, strikes and vanishes.
- Uncommon, Rare and Epic runes are turned off for now: only the Legendary Runes are in play. Runes you already hold
  are kept for when they return.
- Rune of Fel Commandment, Rune of the Threefold Grave and Rune of the Unbroken Onslaught are temporarily removed
  while their designs are reworked. If you had one bound, it is released when you log in: choose another in the rune panel.
- Rune debuffs show their real kind: Bloodletting, Open Wound and Ghostfang are Bleeds, Grave Pestilence is a
  Disease, the rest are Magic. They all showed as Poisons before, and counted as slows.

### Combat and classes

- Energy regenerates 25% faster.
- Sinister Strike costs 30 Energy, down from 45.

- Enemy casters keep casting after an interrupt. A kicked caster used to run into melee and stay there; it now goes
  back to range once its spells are usable again (dungeons and the open world).
- Hunters no longer need ammo. Bows, guns and crossbows shoot without arrows or bullets, and every shot carries the
  damage of the ammo for your level. Leftover ammo is removed from your bags, and vendors no longer sell it.
- Combo points no longer build up on their own. Honor Among Thieves now counts only your party's critical strikes,
  not your own (a Hero crits with every class's spells, so it filled your combo points by itself).
- Death Knight abilities dim when you run out of runes.
- Holy Light and Seal of Righteousness can be picked again, and they stay after you log out.
- Shattered Sun: each player's shards are their own and no longer replace another player's.
- Warrior stances can be left: cast the stance you are in again (its buff is hidden, so there was no way out).

### Pets

- Tame Beast now comes with Revive Pet (from level 1).
- Fixed being stuck without a pet after a prestige: your tamed pet comes back as your current pet, so Call Pet works
  and Tame Beast is no longer refused with "too many pets".

### Specializations

- Changing specialization keeps the buffs, pet and totems that both specializations share. Anything the new
  specialization doesn't have is removed.

### Items and vendors

- Dungeon drops now match your level. Gear above the party's level (the lowest player's) drops as a piece of the
  same slot and armor or weapon type at that level, so you can wear it right away.
- Food and drink vendors only show what you can use at your level. Burning Crusade and Wrath vendors also sell the
  standard bread and water.

### Wildcard

- Talents that work with a resource (Energy, Rage, mana, combo points, a pet's Focus) are only rolled for Heroes who
  use it: no more Energy talents on a caster.
- Travel Form, Aquatic Form and Flight Form are no longer rolled.
- Buffs, auras and totems for one kind of fighting now count for the roles they serve: Devotion Aura is no longer
  rolled for a Ranged Hero.

### Interface

- The Talents button opens the Talents list.
- The spellbook keeps working after learning abilities or swapping Legendary Runes (the rune addon kept refreshing
  it, which left its buttons unusable).
- Throw is no longer put on your action bar at every login and prestige.

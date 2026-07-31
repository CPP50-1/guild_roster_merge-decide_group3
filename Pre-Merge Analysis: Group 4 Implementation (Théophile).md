# Pre-Merge Analysis: Group 4 vs Group 1 & 3 Implementation

## Implementation Overview
* **Classes & Attributes:**
  * `Character` (and subclasses like `Warrior`, `Mage`, `Rogue`, `Paladin`): Core attributes include `name` (String), `hp` (Int), `level` (Int), and a class-level `base_hp` ([guild/models.py](https://github.com/DesignThinkerer/guild_roster_group_4/blob/dev/guild/models.py)).
  * `Item`: Attributes include `name` (String), `rarity` (IntEnum), and `value` (Int) ([guild/items.py](https://github.com/DesignThinkerer/guild_roster_group_4/blob/dev/guild/items.py)).
  * `Quest`: Represented primarily as dictionaries with keys like `name`, `reward_gold`, and `min_level` ([guild/quests.py](https://github.com/DesignThinkerer/guild_roster_group_4/blob/dev/guild/quests.py)).
  * Utility Classes: `Roster` (container), `RosterIterator`, `OrderedSet`, `StatCalculator`, and descriptor classes (`StringField`, `IntField`, `FloatField`) ([guild/roster.py](https://github.com/DesignThinkerer/guild_roster_group_4/blob/dev/guild/roster.py)) ([guild/fields.py](https://github.com/DesignThinkerer/guild_roster_group_4/blob/dev/guild/fields.py)).

* **System Interactions & Orchestration:**
  * `combat.py` models a turn-based combat coroutine utilizing bidirectional Python generators (managing state via `yield`, receiving actions via `.send()`, and handling interrupts via `.throw()`).
  * `dungeon.py` implements lazy, infinite sequences using `yield from` delegation (`dungeon_floors` delegating to `floor_encounters`), alongside an atomic rollback mechanism utilizing `@contextmanager`.
  * `exceptions.py` acts as the error architecture contract, establishing the `GuildError` and `ValidationError` trees that `fields.py` and `combat.py` must strictly adhere to.

<!--

```python
classDiagram
%% ==========================================
%% METACLASS ARCHITECTURE
%% ==========================================
class GuildMeta {
<>
+Dict registry$
+new(mcs, name, bases, namespace)
}

%% ==========================================
%% CORE DOMAIN ENTITIES (models.py, items.py, quests.py)
%% ==========================================
class Character {
    +StringField name
    +IntField hp
    +IntField level
    +int base_hp
    +__init__(name, level)
    +describe_role() str
    +__repr__() str
    +__str__() str
    +__eq__(other) bool
    +__hash__() int
    +__lt__(other) bool
    +__bool__() bool
}
Character ..> GuildMeta : <<instanceOf>>

class Rarity {
    <<enumeration>>
    COMMON
    UNCOMMON
    RARE
    EPIC
    LEGENDARY
}

class Item {
    +String name
    +Rarity rarity
    +int value
    +__init__(name, rarity, value)
    +__repr__() str
    +__str__() str
    +__eq__(other) bool
    +__hash__() int
    +__lt__(other) bool
    +__bool__() bool
}
Item *-- Rarity : has

class Quest {
    <<Conceptual / Dict>>
    +String name
    +int reward_gold
    +int min_level
}

%% ==========================================
%% ROSTER & COLLECTIONS (roster.py)
%% ==========================================
class Roster {
    -List~Character~ _characters
    +__init__(characters)
    +__getitem__(index) Character
    +__setitem__(index, value)
    +__delitem__(index)
    +__contains__(item) bool
    +__len__() int
    +__iter__() RosterIterator
    +__repr__() str
    +add(Character)
    +alive_characters() Iterator~Character~
    +sorted_by_level() List~Character~
}

class RosterIterator {
    -List~Character~ _characters
    -int _index
    +__init__(characters)
    +__iter__() RosterIterator
    +__next__() Character
}

class OrderedSet {
    -Dict _data
    +__init__(items)
    +add(item)
    +discard(item)
    +__contains__(item) bool
    +__iter__() Iterator
    +__len__() int
    +__repr__() str
    +__eq__(other) bool
}

class StatCalculator {
    -Dict _cache
    +int calls
    +int cache_hits
    +__init__()
    +__call__(character, difficulty) int
}

Roster o-- Character : contains
Roster ..> RosterIterator : creates
Character "many" <..> "many" Item : owns (N-N)
Character "many" <..> "many" Quest : assigned_to (N-N)

%% ==========================================
%% FIELDS & DESCRIPTORS (fields.py)
%% ==========================================
class Field {
    +String name
    +String private_name
    +__set_name__(owner, name)
    +__get__(instance, owner)
    +__set__(instance, value)
    +__delete__(instance)
    +validate(value)
}
class Validated {
    +Type expected_type
    +bool required
    +float minimum
    +float maximum
    +__init__(expected_type, required, minimum, maximum)
    +validate(value)
}
class StringField {
    +int max_length
    +__init__(required, max_length)
    +validate(value)
}
class IntField {
    +__init__(required, minimum, maximum)
}
class FloatField {
    +__init__(required, minimum, maximum)
    +validate(value)
}

Field <|-- Validated
Validated <|-- StringField
Validated <|-- IntField
Validated <|-- FloatField

Character *-- StringField : uses
Character *-- IntField : uses

%% ==========================================
%% EXCEPTIONS HIERARCHY (exceptions.py & combat.py)
%% ==========================================
class GuildError { <<Exception>> }
class AmbushError { <<Exception>> }
class ValidationError { <<Exception>> }
class RequiredFieldError
class TypeMismatchError
class RangeError
class ValidationErrorGroup {
    +List~ValidationError~ errors
}

GuildError <|-- AmbushError
GuildError <|-- ValidationError
ValidationError <|-- RequiredFieldError
ValidationError <|-- TypeMismatchError
ValidationError <|-- RangeError
ValidationError <|-- ValidationErrorGroup

%% ==========================================
%% OOP HIERARCHY & MIXINS (models.py)
%% ==========================================
class Warrior {
    +int base_hp = 15
    +describe_role() str
}
class Mage {
    +int base_hp = 8
    +describe_role() str
}
class Rogue {
    +int base_hp = 10
    +describe_role() str
}
Character <|-- Warrior
Character <|-- Mage
Character <|-- Rogue

class HealerMixin {
    +int heal_power
    +describe_role() str
    +heal(target, amount) int
}
class TankMixin {
    +int taunt_radius
    +describe_role() str
    +taunt(enemies) list
}
class LoggableMixin {
    -List _log
    +List log
    +__init__(*args, **kwargs)
    +__setattr__(name, value)
}

class Paladin {
    +int base_hp = 20
}

Warrior <|-- Paladin
HealerMixin <|-- Paladin
TankMixin <|-- Paladin

class LoggedMage
Mage <|-- LoggedMage
LoggableMixin <|-- LoggedMage

%% ==========================================
%% SYSTEM ORCHESTRATION & UTILITIES
%% ==========================================
class exceptions {
    <<module>>
    +batch_validation() ContextManager
}

class combat {
    <<module>>
    +battle(character, combat_log, enemy_name, ...) Generator
}

class dungeon {
    <<module>>
    +floor_encounters(floor_number, dungeon_log) Iterator
    +dungeon_floors(dungeon_log) Iterator
    +guild_transaction(treasury) ContextManager
}

combat ..> AmbushError : throws
combat ..> Character : mutates
exceptions ..> ValidationErrorGroup : throws
```
-->

[![](https://mermaid.ink/img/pako:eNrNGGtv2zbwrxDCWtip4iVpUqdGGsBw1NSAH5nsbu1gQKAlRiYqUS5FJXGz9LfvSL0oy44z98vyJeLd8Y73vvOj4UYeMTqGG-A4vqLY5zicsVev0IcX_ynyoTXt9gbdyQR17d6n_tTqTT_b1n_mpJ6BrhMaeEMiMHqcsYvLGXtzRV2BOPFpLPjqNwAwct8I3dhEDIfERHMck-wQL7FLmjP2NGP7KNIb2xa6Gg-7_RGyRtP-tG9NUCMEKwVxa7kyERUkTL--JyQW8rO5p569BebYFYRLPRH8vZkITpn_kZLAU8pk4D4TKWyxXIcE5I4EGZAyoSzhFGSOQxkVjtNIzaSImxnOI7HL6Zw4PApIo4nAtMUtTpYcblWB8F2Dke8AisSC8CaaR1FQIBY4XihqeFQBDMQWanlQ1CkUfFfaptW61CKigy4uKIsFZi4Z315eSi-n1rQxp2KVm_LigrAkJBwLGjFJJoG98XA4HqXfn0f6ye7KaJVf1k2_l34NrGtrdNW1v2bBlIrpg__X_KW7KnsFV_80v9zhICGbvZLSmilJ83_kA6XqweFhbtoOAo6lJf6Q8V_auxeBS5YiwQH6HcmEza2-wUrSIpzcY-45fhR4GjSkzMlies8MtseTqWWj1-DtwQDqUH88ggzmUQzB9AvJaisGubqHAyhFP4sg_YkcN_-O171cYkrn-kTIQgJYyjzy0CxrQenqKkktPqAiVVgUCDdiAkOOSAwQrLk5IKwWE0CWhlWqJPgd8iZ6thxgz2sUb85l44DeEc0ScCPnpdkqI44jLojnzFepv4F2zaaVtKu-7OVuOJRB5SgLvcQvuyzByINQeM1f2ivH3COceBNS5MWhal2OhwVel686SVOzp_JWXp1p7EJ6VGC7XFs8vvbsTU7fWF_qtUTTbiKw6OHATYKKD1INXewu9PR2cRDElTPgnQUVtfzQ1IM7umNM5NHbWwoCxSp7vHpOlosRlKayT3RQbp2CQLaOtcABKk6wILHeYmZGiNlqZqALeaM4qfrXQdE9i1FjdDhqvuBOWhQ7COxFfQbxLaL87j7F7GPfGlxNoJhdWZOe3b-Zjm0oZrey9f_K5JHODtu7WAZZcnoHtnI0jKpLCiAD5Z5JJ8lTpbSpmpT2aBMpombluo6uVzUiiEaRo4COQhaRRn7hKVfmzwxTKjRdLQkiD0viygoj4JQhZEhD4_meUMjSDHYbRFj1HRomYRWGHzRYEa8VxmbBzsx5mPnF3U_X571HvQviB5mzvlisC9ekFTS75RTj4uMz_OqvL-5_lPbYh8PWd81Yyu7iH0jiwoMzVjpTYTQD1XC5UjVE-Vopp0zZgypDyNIkrhaCA41tgd4nb60vPesmHT0-9S1bLkVfEUSOnJBgIJW5C0ntRuEci1_IYzUXW5zLagwjmJXzv7xEhe-64TyJFzuIMgsCdAehnXlbmUjR5hiZdEMah1i4iwrCxswnFciatGseJcsisFRLX6P4iYj8F2eho6mtHK6pWEeusSqipdBVUW3SayPhBjU3M9S03kiwyQj7Bdt4fKNF2Ws07H_pj_Stdd_w-gtzTstOry-Y6AM6PntukywiZoh9soXD-YsY2JGfbONwfLSDRZnbyuiZRjW4fGQNqASX488nggPCh_SBssprFgB3ltF9Mbtv36wlaUNgDj3SRDiMEibKuSZLI8y-1WUIDKQOxx5N4p1SFHGDMBJSEjdRAAmlCRhEvo_nAakIUYM0coLI17IQlcei2h_A42MTHRx8u5dflb6OhdpO0622UutTyTc4AAXYFleeHGXEedQpH2R3Zky3fhVTWqwK1xUmXuphFYyKTIdWTVJD75OTk6-whQ7RGFLSmkztruwFkJqfp_2B-k1pz4wsO0i5eEOaJwEptu25rEzOXVFd5LICgzEsLkPMQJ_qxpK2oOeYCYgubSJPL8hIMZEMsZWT-rvVajXRNUCyzUOT4SVQCiO2VQhMWxF3CHNlPsi1MQWwJJyrHSC9LkXWVpscp27EjedIfdkXHMExi0EVaRgBm0Cc8NU2A6WmkeO93kM7SCx4dB9XCPQ1JExEumBozpI0G7tezs0wDZ9Tz-gInhDTCAkPsTwaymgzA1YymMGNDnx6mH-bGfBIuLPE7O8oCvNrwNJfGJ1bHMRwSpZyKMp-1S1ICOzCvCdNbXSO354pHkbn0XgwOuft1ln75PT83Xm7fXp6fGoaK0lz1GqfnL0_Ozk-PT992z57Mo0fSuZR69370_bREVxpt09Ojt6fmAbxKJh8mP2qLP89_QvLCFGG?type=png)](https://mermaid.live/edit#pako:eNrNGGtv2zbwrxDCWtip4iVpUqdGGsBw1NSAH5nsbu1gQKAlRiYqUS5FJXGz9LfvSL0oy44z98vyJeLd8Y73vvOj4UYeMTqGG-A4vqLY5zicsVev0IcX_ynyoTXt9gbdyQR17d6n_tTqTT_b1n_mpJ6BrhMaeEMiMHqcsYvLGXtzRV2BOPFpLPjqNwAwct8I3dhEDIfERHMck-wQL7FLmjP2NGP7KNIb2xa6Gg-7_RGyRtP-tG9NUCMEKwVxa7kyERUkTL--JyQW8rO5p569BebYFYRLPRH8vZkITpn_kZLAU8pk4D4TKWyxXIcE5I4EGZAyoSzhFGSOQxkVjtNIzaSImxnOI7HL6Zw4PApIo4nAtMUtTpYcblWB8F2Dke8AisSC8CaaR1FQIBY4XihqeFQBDMQWanlQ1CkUfFfaptW61CKigy4uKIsFZi4Z315eSi-n1rQxp2KVm_LigrAkJBwLGjFJJoG98XA4HqXfn0f6ye7KaJVf1k2_l34NrGtrdNW1v2bBlIrpg__X_KW7KnsFV_80v9zhICGbvZLSmilJ83_kA6XqweFhbtoOAo6lJf6Q8V_auxeBS5YiwQH6HcmEza2-wUrSIpzcY-45fhR4GjSkzMlies8MtseTqWWj1-DtwQDqUH88ggzmUQzB9AvJaisGubqHAyhFP4sg_YkcN_-O171cYkrn-kTIQgJYyjzy0CxrQenqKkktPqAiVVgUCDdiAkOOSAwQrLk5IKwWE0CWhlWqJPgd8iZ6thxgz2sUb85l44DeEc0ScCPnpdkqI44jLojnzFepv4F2zaaVtKu-7OVuOJRB5SgLvcQvuyzByINQeM1f2ivH3COceBNS5MWhal2OhwVel686SVOzp_JWXp1p7EJ6VGC7XFs8vvbsTU7fWF_qtUTTbiKw6OHATYKKD1INXewu9PR2cRDElTPgnQUVtfzQ1IM7umNM5NHbWwoCxSp7vHpOlosRlKayT3RQbp2CQLaOtcABKk6wILHeYmZGiNlqZqALeaM4qfrXQdE9i1FjdDhqvuBOWhQ7COxFfQbxLaL87j7F7GPfGlxNoJhdWZOe3b-Zjm0oZrey9f_K5JHODtu7WAZZcnoHtnI0jKpLCiAD5Z5JJ8lTpbSpmpT2aBMpombluo6uVzUiiEaRo4COQhaRRn7hKVfmzwxTKjRdLQkiD0viygoj4JQhZEhD4_meUMjSDHYbRFj1HRomYRWGHzRYEa8VxmbBzsx5mPnF3U_X571HvQviB5mzvlisC9ekFTS75RTj4uMz_OqvL-5_lPbYh8PWd81Yyu7iH0jiwoMzVjpTYTQD1XC5UjVE-Vopp0zZgypDyNIkrhaCA41tgd4nb60vPesmHT0-9S1bLkVfEUSOnJBgIJW5C0ntRuEci1_IYzUXW5zLagwjmJXzv7xEhe-64TyJFzuIMgsCdAehnXlbmUjR5hiZdEMah1i4iwrCxswnFciatGseJcsisFRLX6P4iYj8F2eho6mtHK6pWEeusSqipdBVUW3SayPhBjU3M9S03kiwyQj7Bdt4fKNF2Ws07H_pj_Stdd_w-gtzTstOry-Y6AM6PntukywiZoh9soXD-YsY2JGfbONwfLSDRZnbyuiZRjW4fGQNqASX488nggPCh_SBssprFgB3ltF9Mbtv36wlaUNgDj3SRDiMEibKuSZLI8y-1WUIDKQOxx5N4p1SFHGDMBJSEjdRAAmlCRhEvo_nAakIUYM0coLI17IQlcei2h_A42MTHRx8u5dflb6OhdpO0622UutTyTc4AAXYFleeHGXEedQpH2R3Zky3fhVTWqwK1xUmXuphFYyKTIdWTVJD75OTk6-whQ7RGFLSmkztruwFkJqfp_2B-k1pz4wsO0i5eEOaJwEptu25rEzOXVFd5LICgzEsLkPMQJ_qxpK2oOeYCYgubSJPL8hIMZEMsZWT-rvVajXRNUCyzUOT4SVQCiO2VQhMWxF3CHNlPsi1MQWwJJyrHSC9LkXWVpscp27EjedIfdkXHMExi0EVaRgBm0Cc8NU2A6WmkeO93kM7SCx4dB9XCPQ1JExEumBozpI0G7tezs0wDZ9Tz-gInhDTCAkPsTwaymgzA1YymMGNDnx6mH-bGfBIuLPE7O8oCvNrwNJfGJ1bHMRwSpZyKMp-1S2gnMAyzHvS1kbn-O2RYmJ0Ho0Ho3Pebp21T07P352326enx6emsVI0rfbJ2fuzk-PT89O37bMn0_ihhB613r0_bR8dwZV2--Tk6P2JaRCPgs2H2c_K8t_Tvx3dUcw)

* **Relations Modeling:** The architecture heavily relies on descriptors for automatic field validation on models, and a metaclass (`GuildMeta`) acting as an ORM-style registry to automatically collect concrete subclass definitions at load time rather than instantiation time ([guild/models.py](https://github.com/DesignThinkerer/guild_roster_group_4/blob/dev/guild/models.py)).
* **Character Hierarchy:** Instead of a deep, conflicting inheritance tree, the `Character` base class utilizes cooperative multiple inheritance via Mixins (`HealerMixin`, `TankMixin`, `LoggableMixin`). This allows complex classes like `Paladin` to horizontally inherit traits (healing, tanking) cleanly ([guild/models.py](https://github.com/DesignThinkerer/guild_roster_group_4/blob/dev/guild/models.py)).
* **Roster:** The `Roster` object operates as a fully encapsulated container implementing the full Python container protocol (`__getitem__`, `__setitem__`, `__contains__`, etc.). Iteration is handled by a custom-built `RosterIterator` class to strictly adhere to the iterator protocol from scratch ([guild/roster.py](https://github.com/DesignThinkerer/guild_roster_group_4/blob/dev/guild/roster.py)).
* **Quest Entities:** Quests are structured as continuous data streams (`Dict[str, object]`) generated by static sources. They are processed using a functional `itertools` pipeline (e.g., `itertools.chain` for combining streams, `itertools.takewhile` for filtering, and `itertools.groupby` for aggregation) ([guild/quests.py](https://github.com/DesignThinkerer/guild_roster_group_4/blob/dev/guild/quests.py)).

## Relation Types (1-N vs N-N)

* **Character ↔ Quest:** **N-N (Many-to-Many).** A single character can be assigned to multiple concurrent quests, and a single quest posting can have multiple eligible characters assigned to it (as evidenced by the `eligible_assignments` method generating combinations via `itertools.product`) ([guild/quests.py](https://github.com/DesignThinkerer/guild_roster_group_4/blob/dev/guild/quests.py)).
* **Character ↔ Item:** **N-N (Many-to-Many).** A character holds multiple items in an inventory simultaneously, and the exact same item type (e.g., "Common Iron Sword") can be held by numerous different characters across the guild ([guild/items.py](https://github.com/DesignThinkerer/guild_roster_group_4/blob/dev/guild/items.py)).
* **Guild/Roster ↔ Character:** **1-N (One-to-Many).** A specific roster instance logically contains many characters, but in a strict guild domain context, a character instance belongs to one guild roster at a time ([guild/roster.py](https://github.com/DesignThinkerer/guild_roster_group_4/blob/dev/guild/roster.py)).

## Divergences from Other Groups

* **Divergences to Group 1:** Group 1 fails to sort their data before applying `itertools.groupby` in their `group_roster_by_role` method, which creates fragmented, non-consecutive grouping ([guild/quests.py](https://github.com/CPP50-1/guild_roster_group1/blob/develop/guild/quests.py)). Additionally, their `HealerMixin.heal()` calculates the correct HP but fails to persist it back to the `target.hp` attribute ([guild/models.py](https://github.com/CPP50-1/guild_roster_group1/blob/develop/guild/models.py)). Finally, in `combat.py`, Group 1 catches `AmbushError` but **forgets to apply the damage to the character**, completely breaking the ambush mechanic.
* **Divergences to Group 3:** Group 3 completely skipped the combat generator (`combat.py` is an empty `NotImplementedError`). Group 3 also has a critical hash contract violation: their `Character.__hash__` includes `hp`, but their `__eq__` does not. This breaks dictionary/set behavior when characters take damage ([guild/models.py](https://github.com/CPP50-1/groupe3-guild_roster/blob/main/guild/models.py)). Furthermore, while they built a `RosterIterator`, they bypassed it completely in `Roster.__iter__`, returning a standard list iterator instead ([guild/roster.py](https://github.com/CPP50-1/groupe3-guild_roster/blob/main/guild/roster.py)). They also accidentally deleted a crucial exceptions import in their `fields.py` ([guild/fields.py](https://github.com/CPP50-1/groupe3-guild_roster/blob/main/guild/fields.py)).
* **General Divergence (`GuildMeta`):** Note: `GuildMeta` implementation varies between forks — some keep it as TODO; verify per-repo before choosing a base branch ([guild/models.py](https://github.com/CPP50-1/guild_roster_group1/blob/develop/guild/models.py)) ([guild/models.py](https://github.com/CPP50-1/groupe3-guild_roster/blob/main/guild/models.py)).
* **General Divergence (Transaction Rollbacks):** Groups 1 and 3 catch standard `Exception` in `dungeon.py`'s `guild_transaction`. Group 4 catches `BaseException`, making it the only fork safe against `GeneratorExit` or system interrupts during a rollback.

## Comparative Analysis

* **What Group 4 Implemented Better:** Group 4 is the only group to correctly use `except BaseException:` in the `guild_transaction` context manager, ensuring safe rollbacks. Group 4 perfectly handled the bidirectional `battle` generator, ensuring `.throw(AmbushError)` correctly mutates state (unlike Group 1) and didn't skip the assignment (unlike Group 3). Group 4 correctly understood the functional requirements of `itertools.groupby` by sorting the roster first, preventing data fragmentation ([guild/quests.py](https://github.com/DesignThinkerer/guild_roster_group_4/blob/dev/guild/quests.py)). Group 4's `FloatField` implementation is also cleaner, smartly reusing the parent `Validated` class logic rather than rewriting type-checks from scratch ([guild/fields.py](https://github.com/DesignThinkerer/guild_roster_group_4/blob/dev/guild/fields.py)). Overall, the architectural boundaries (using the custom iterator properly) were respected better ([guild/roster.py](https://github.com/DesignThinkerer/guild_roster_group_4/blob/dev/guild/roster.py)).
* **What Groups 1 & 3 Implemented Better:** In Day 1, the developers were tasked with writing Character.__bool__ to return True while the character is alive (HP > 0). Group 1 actually used the dunder method they built to evaluate the character's truthiness in the while loop, which is a great Pythonic practice! Group 1's Day 1 dunder implementations avoided the `Paladin` repr trap and are robust for the tests as-is (though slightly verbose) ([guild/models.py](https://github.com/CPP50-1/guild_roster_group1/blob/develop/guild/models.py)). In contrast, Group 4's `Character.__repr__` uses `describe_role()` as the type label; when `Paladin` inherits from mixins this will show e.g. `'Warrior + Tank + Healer(...)'` instead of `'Paladin(...)'` ([guild/models.py](https://github.com/DesignThinkerer/guild_roster_group_4/blob/dev/guild/models.py)). Additionally, Group 3 wrote the cleanest `quests.py` pipeline**, matching Group 4's correct sorting mechanism for `itertools.groupby` (which Group 1 failed), while successfully utilizing cleaner Pythonic list comprehensions for `itertools.product` over Group 4's heavier `list(filter(lambda...))` approach. Group 3 implemented a safe `isinstance(other, Character)` check inside their `Character.__eq__` method before attempting to access attributes like `other.name` and `other.level`. In contrast, Group 4 completely omitted this safety check in their `Character.__eq__` method. Because Group 4 immediately attempts to check `self.name == other.name`, comparing a Group 4 `Character` to an unrelated Python object (like a string or an integer) will cause a hard crash (`AttributeError`), whereas Group 3's code will safely handle the comparison.

## Discussion & Domain Logic Debate

**Discrepancy 1: Character ↔ Item Relation**

* **Domain Logic Argument:** A character does not pause existence to hold only one item; they have an inventory with multiple items. Likewise, an item (like a generic health potion or standard sword) is not completely unique to one character across the whole game world. Crucially, tracking relationship-owned attributes, such as "Quantity" (how many of this item the character holds), cannot logically live on the `Character` table or the `Item` table. It belongs strictly to the *pairing* of the two.
* **Proposed Resolution:** The relation must be modeled strictly as N-N with a junction table (e.g., `character_inventory`) to handle the pairing and hold the `quantity` attribute.

**Discrepancy 2: Character ↔ Quest Relation**

* **Domain Logic Argument:** If another group argues for a 1-N relation (placing a `quest_id` directly on the Character), this violates the domain reality that a character can undertake multiple quests simultaneously (e.g., a daily quest and a guild quest). Furthermore, a single quest posting might require a party of characters. Crucially, tracking relationship-owned attributes—such as the `status` of a specific character's progress on a quest or the `date_assigned`—requires a junction table, as these attributes belong neither to the generic quest nor the character alone, but to the assignment itself.
* **Proposed Resolution:** Do not average out the implementations. The logic demands an N-N relationship (e.g., `character_quest_assignments` junction table) to allow many-to-many associations and securely store attributes tied strictly to the assignment.

## Merge Readiness Checklist

Before merging, pick the target base fork/branch, apply the fixes below, run the full pytest suite, and only then open the integration PR. Any failing metaclass/mixin tests must be resolved before final integration.

* [ ] Preserve Orchestration: Keep Group 4's combat.py and dungeon.py as the source of truth, as they handle AmbushError state mutation and BaseException rollbacks correctly.
* [ ] Fix MRO `__repr__` output (`models.py`): Make `Character.__repr__` use `type(self).__name__` instead of `describe_role()` ([guild/models.py](https://github.com/DesignThinkerer/guild_roster_group_4/blob/dev/guild/models.py)) to fix Mixin naming:

```python
def __repr__(self) -> str:
    return f"{type(self).__name__}(name='{self.name}', level={self.level}, hp={self.hp})"
```


* [ ] Fix Hash Contract (models.py): Ensure `Character.__hash__` uses the same identity fields as `__eq__` (`type`, `name`, `level`) ([guild/models.py](https://github.com/CPP50-1/groupe3-guild_roster/blob/main/guild/models.py) (do not hash `hp`, as mutable attributes break Sets):

```python
def __hash__(self) -> int:
    return hash((type(self), self.name, self.level))
```

* [ ] Write Missing Coverage Tests:
 ** [ ] Write a test asserting that a Character's hash remains identical before and after taking damage.
 ** [ ] Write a test ensuring group_roster_by_role returns exactly one group per role, even if the roles are inserted out of order.
* [ ] Implement `FloatField` to accept float or int (not bool) and raise project exception types (`RequiredFieldError` / `TypeMismatchError` / `RangeError`) ([guild/fields.py](https://github.com/CPP50-1/groupe3-guild_roster/blob/main/guild/fields.py)).
* [ ] Fix grouping (quests.py): In `group_roster_by_role`, sort by role before `itertools.groupby` ([guild/quests.py](https://github.com/CPP50-1/guild_roster_group1/blob/develop/guild/quests.py)).
* [ ] Fix healing logic (models.py): IIn `HealerMixin.heal`, persist healed HP to `target.hp` (not just return a value) ([guild/models.py](https://github.com/CPP50-1/guild_roster_group1/blob/develop/guild/models.py)).
* [ ] Enforce Iterator Protocol (roster.py): Ensure `Roster.__iter__` returns the custom `RosterIterator` (not a list iterator) ([guild/roster.py](https://github.com/CPP50-1/groupe3-guild_roster/blob/main/guild/roster.py)).
* [ ] Fix Imports (fields.py): Ensure `fields.py` imports project exceptions where needed: `from .exceptions import RangeError, RequiredFieldError, TypeMismatchError` ([guild/fields.py](https://github.com/CPP50-1/groupe3-guild_roster/blob/main/guild/fields.py)).
* [ ] Run the full pytest suite on the chosen base branch and fix any failing metaclass/mixin tests before opening the integration PR.

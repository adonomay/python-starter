import random

ONE_MILLION = 1000000
MINIMUM_PARTICIPANTS = 3


class NotEnoughParticipantsError(Exception):
    """Raised when there aren't enough participants for Secret Santa."""


class NoValidAssignmentError(Exception):
    """Raised when constraints make a valid assignment impossible."""


class UnknownParticipantInFamilyError(Exception):
    """Raised when an immediate family unit names someone not in the participant list."""


def get_secret_santa_assignment_map(participants: set[str]) -> dict[str, str]:
    """Assign each participant a recipient to buy a gift for.

    Returns {giver: recipient, giver2: recipient2, ...} where nobody is their own Secret Santa.

    Raises NotEnoughParticipantsError if fewer than 3 participants are provided.
    """
    if len(participants) < MINIMUM_PARTICIPANTS:
        raise NotEnoughParticipantsError(
            f"Secret Santa requires at least {MINIMUM_PARTICIPANTS} participants"
        )

    # Convert to list so we can shuffle
    list_of_participants = list(participants)

    # random.shuffle mutates in-place; we must keep the original list intact so we can
    # zip it together with a valid permutation once we find one.
    list_of_recipients = list_of_participants.copy()

    # The probability that a random shuffle is a valid derangement converges to 1/e (~36.8%)
    # regardless of n, so expected attempts is ~e (~2.7) for any list size.
    # See https://en.wikipedia.org/wiki/Derangement for details.
    while True:
        random.shuffle(list_of_recipients)
        assignment = dict(zip(list_of_participants, list_of_recipients))
        if all(giver != recipient for giver, recipient in assignment.items()):
            return assignment


def get_same_immediate_family_pairs(
    immediate_families: list[set[str]] | None,
) -> set[tuple[str, str]]:
    """
    immediate_families is a set of family units; each unit is a set of people
    (spouses, parents, children) who should not be paired with one another for
    Secret Santa because they already buy each other gifts.

    Nothing prohibits one person from being part of two immediate families. It's a judgement-free zone.
    """
    if not immediate_families:
        return set()

    return {
        (giver, recipient)
        for family in immediate_families
        for giver in family
        for recipient in family
        if giver != recipient
    }


# This is an extremely minimalist approach to data storage -- we initialize this list at module
# import time, and modify it as secret santa assignment maps are generated.
# There is a less stateful alternative, requiring the caller to pass previous years that should
# not be duplicated as a parameter. It's more generalizable as well, but makes the caller (uncle whoever)
# responsible for retaining, or retrieving from e.g. a database, assignment maps from previous
# years. In a real world use case where several families might use this, that complexity would be
# warranted.
previous_secret_santa_assignment_maps = []


def get_pairs_from_previous_years(
    number_of_years_to_go_back: int,
) -> set[tuple[str, str]]:
    """Compose a set of (giver, recipient) pairs from previous-year Secret Santa maps into a set"""
    return {
        # String tuples are immutable and hashable into a set, for which
        # lookup is very fast (~O(1)). Fast lookup will be helpful later,
        # when we test new assignments for membership in this set of pairs.
        (giver, recipient)
        # Take the n most recent Secret Santa assignment maps
        for past_map in previous_secret_santa_assignment_maps[
            -number_of_years_to_go_back:
        ]
        for giver, recipient in past_map.items()
    }


def confirm_immediate_family_members_are_all_recognized_participants(
    participants: set[str],
    immediate_families: list[set[str]] = [],
) -> None:
    """Raises UnknownParticipantInFamilyError if an immediate family contains an unrecognized participant"""
    if not immediate_families:
        return

    unknown = {
        member
        for family in immediate_families
        for member in family
        if member not in participants
    }
    if unknown:
        raise UnknownParticipantInFamilyError(
            f"Immediate family members not in participant list: {sorted(unknown)}"
        )


# Similarly, this function signature is easy to generalize, taking the number of
# relevant past years to dig into as a parameter. YAGNI again, until proven otherwise.
def get_secret_santa_assignment_map_with_no_repeats_from_the_previous_two_years(
    participants: set[str],
    # allowing multiple types here is a slight anti-pattern but preferable to
    # mutable default arguments in Python
    immediate_families: list[set[str]] | None = None,
) -> dict[str, str]:
    """Returns a dictionary of Secret Santa assignments, avoiding immediate-family pairings and repeats from the past two years.

    Raises NoValidAssignmentError if constraints make assignment impossible.
    """
    confirm_immediate_family_members_are_all_recognized_participants(
        participants, immediate_families
    )
    same_immediate_family_pairs = get_same_immediate_family_pairs(immediate_families)

    # The tradeoff between simple-for-the-caller ("you don't have to pass in last year's assignments")
    # and simple-for-the-codebase (no persistent state to manage) sits here. The persistent-ish state
    # adds side effects to this function, significantly increasing the complexity.
    secret_santa_pairs_from_previous_years = get_pairs_from_previous_years(
        number_of_years_to_go_back=2,
    )

    giver_recipient_pairs_that_are_not_allowed = (
        same_immediate_family_pairs | secret_santa_pairs_from_previous_years
    )

    # With the restrictions of no-previous-year-assignments allowed,
    # and no-immediate-family-members allowed, the number of valid Secret Santa
    # maps can become extremely small after several years or in a very family-heavy
    # group of participants. In those cases, try a million times. Secret Santa
    # doesn't make sense in a group so big that people don't know each other at all -- we
    # can reasonably expect a few hundred participants, but more than that takes this
    # from "secret santa" to "general math problem."
    for _ in range(ONE_MILLION):
        assignment_map = get_secret_santa_assignment_map(participants)

        if any(
            (giver, recipient) in giver_recipient_pairs_that_are_not_allowed
            for giver, recipient in assignment_map.items()
        ):
            continue
        previous_secret_santa_assignment_maps.append(assignment_map)
        return assignment_map

    raise NoValidAssignmentError(
        f"No valid assignment found after {ONE_MILLION} attempts. You may be attempting to find a very restricted Secret Santa arrangement."
    )

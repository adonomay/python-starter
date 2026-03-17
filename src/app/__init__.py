import random
from collections import Counter

_MAX_ATTEMPTS = 1000
MINIMUM_PARTICIPANTS = 3


class DuplicateParticipantError(Exception):
    """Raised when the participant list contains duplicate names."""


class NotEnoughParticipantsError(Exception):
    """Raised when there aren't enough participants for Secret Santa."""


class NoValidAssignmentError(Exception):
    """Raised when constraints make a valid assignment impossible."""


class NoDerangementFound(Exception):
    """Raised when no derangements could be found for a given list of strings"""


class UnknownParticipantInFamilyError(Exception):
    """Raised when an immediate family unit names someone not in the participant list."""


def get_secret_santa_assignment_map(participants: list[str]) -> dict[str, str]:
    """Assign each participant a recipient to buy a gift for.

    Returns {giver: recipient, giver2: recipient2, ...} where nobody is their own Secret Santa.

    Raises DuplicateParticipantError if any names repeat.
    Raises NotEnoughParticipantsError if fewer than 3 participants are provided.
    """

    # Reporting duplicates is a little more code to maintain, but
    # it makes correcting the bad input _much_ easier for the end user
    duplicates = [p for p, count in Counter(participants).items() if count > 1]
    if duplicates:
        raise DuplicateParticipantError(f"Duplicate participants: {sorted(duplicates)}")

    if len(participants) < MINIMUM_PARTICIPANTS:
        raise NotEnoughParticipantsError(
            f"Secret Santa requires at least {MINIMUM_PARTICIPANTS} participants"
        )

    # random.shuffle mutates in-place; we must keep the original list intact so we can
    # zip it together with a valid permutation once we find one.
    recipients = participants.copy()

    # The probability that a random shuffle is a valid derangement converges to 1/e (~36.8%)
    # regardless of n, so expected attempts is ~e (~2.7) for any list size.
    # See https://en.wikipedia.org/wiki/Derangement for details.
    # _MAX_ATTEMPTS is not a search budget that needs scaling; if we hit this many
    # attempts, something is wrong with the inputs. Better to raise an explicit, specific
    # exception than sit in a for-loop forever.
    for _ in range(_MAX_ATTEMPTS):
        random.shuffle(recipients)
        assignment = dict(zip(participants, recipients))
        if all(giver != recipient for giver, recipient in assignment.items()):
            return assignment

    raise NoDerangementFound("No valid derangement found")


def get_same_immediate_family_pairs(
    immediate_families: list[set[str]] | None = None,
) -> set[tuple[str, str]]:
    """
    immediate_families is a list of family units; each unit is the set of people
    (spouses, parents, children) who should not be paired with one another.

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
        # lookup is very fast (O(1))
        (giver, recipient)
        # Take the two most recent Secret Santa assignment maps
        for past_map in previous_secret_santa_assignment_maps[
            -number_of_years_to_go_back:
        ]
        for giver, recipient in past_map.items()
    }


# Similarly, this function signature is very easily generalizable, taking the number of
# relevant past years to dig into as a parameter. YAGNI again, until proven otherwise.
def get_secret_santa_assignment_map_with_no_repeats_from_the_previous_two_years(
    participants: list[str],
    immediate_families: list[set[str]] | None = None,
) -> dict[str, str]:
    """Assign Secret Santas avoiding immediate-family pairings and repeats from the past two years.

    Raises NoValidAssignmentError if constraints make assignment impossible.
    """
    if immediate_families:
        participant_set = set(participants)
        unknown = {
            member
            for unit in immediate_families
            for member in unit
            if member not in participant_set
        }
        if unknown:
            raise UnknownParticipantInFamilyError(
                f"Immediate family members not in participant list: {sorted(unknown)}"
            )

    same_immediate_family_pairs = get_same_immediate_family_pairs(immediate_families)
    secret_santa_pairs_from_previous_years = get_pairs_from_previous_years(
        number_of_years_to_go_back=2,
    )
    giver_recipient_pairs_that_are_not_allowed = (
        same_immediate_family_pairs | secret_santa_pairs_from_previous_years
    )

    for _ in range(_MAX_ATTEMPTS):
        assignment_map = get_secret_santa_assignment_map(participants)

        if any(
            (giver, recipient) in giver_recipient_pairs_that_are_not_allowed
            for giver, recipient in assignment_map.items()
        ):
            continue
        previous_secret_santa_assignment_maps.append(assignment_map)
        return assignment_map

    raise NoValidAssignmentError(
        f"No valid assignment found after {_MAX_ATTEMPTS} attempts"
    )

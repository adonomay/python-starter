import uuid

import pytest

import app as app_module
from app import (
    DuplicateParticipantError,
    NoValidAssignmentError,
    NotEnoughParticipantsError,
    UnknownParticipantInFamilyError,
    get_secret_santa_assignment_map,
    get_secret_santa_assignment_map_with_no_repeats_from_the_previous_two_years,
)

FAMILY = ["alice", "bob", "carol", "dave"]



@pytest.mark.parametrize(
    "participants",
    [
        pytest.param(FAMILY, id="small_family"),
        pytest.param([str(uuid.uuid4()) for _ in range(100)], id="big_family"),
    ],
)
def test_nobody_is_their_own_santa(participants):
    assignments = get_secret_santa_assignment_map(participants)
    assert all(giver != recipient for giver, recipient in assignments.items())


def test_everyone_gives_and_receives():
    assignments = get_secret_santa_assignment_map(FAMILY)
    assert set(assignments.keys()) == set(FAMILY)
    assert set(assignments.values()) == set(FAMILY)


def test_no_immediate_family_pairings():
    # alice & bob are a couple; carol, dave & eve are a nuclear family
    participants = ["alice", "bob", "carol", "dave", "eve", "frank"]
    immediate_families = frozenset([frozenset(["alice", "bob"]), frozenset(["carol", "dave", "eve"])])
    assignments = (
        get_secret_santa_assignment_map_with_no_repeats_from_the_previous_two_years(
            participants, immediate_families
        )
    )
    for giver, recipient in assignments.items():
        for unit in immediate_families:
            assert not (giver in unit and recipient in unit), (
                f"{giver} and {recipient} are in the same immediate family"
            )


def test_raises_when_immediate_family_member_is_not_a_participant():
    participants = ["alice", "bob", "carol", "dave"]
    immediate_families = frozenset([frozenset(["alice", "bob"]), frozenset(["carol", "dave", "typo_name"])])
    with pytest.raises(UnknownParticipantInFamilyError):
        get_secret_santa_assignment_map_with_no_repeats_from_the_previous_two_years(
            participants, immediate_families
        )


def test_raises_when_immediate_family_makes_assignment_impossible():
    # If all participants are in the same family unit, no valid assignment exists
    participants = ["alice", "bob", "carol"]
    immediate_families = frozenset([frozenset(["alice", "bob", "carol"])])
    with pytest.raises(NoValidAssignmentError):
        get_secret_santa_assignment_map_with_no_repeats_from_the_previous_two_years(
            participants, immediate_families
        )


def test_previous_year_assignments_are_not_repeated(fresh_assignment_history):
    # Run two years and confirm no giver->recipient pair repeats
    year_1 = (
        get_secret_santa_assignment_map_with_no_repeats_from_the_previous_two_years(
            FAMILY
        )
    )
    year_2 = (
        get_secret_santa_assignment_map_with_no_repeats_from_the_previous_two_years(
            FAMILY
        )
    )
    assert not any(
        year_2.get(giver) == recipient for giver, recipient in year_1.items()
    )


def test_raises_when_history_makes_assignment_impossible(fresh_assignment_history):
    # With 3 participants there are only 2 derangements:
    # alice can get a gift for bob, or carol.
    # After 2 years all pairs are forbidden.
    trio = ["alice", "bob", "carol"]
    get_secret_santa_assignment_map_with_no_repeats_from_the_previous_two_years(trio)
    get_secret_santa_assignment_map_with_no_repeats_from_the_previous_two_years(trio)
    with pytest.raises(NoValidAssignmentError):
        get_secret_santa_assignment_map_with_no_repeats_from_the_previous_two_years(
            trio
        )


@pytest.mark.parametrize(
    "participants",
    [
        pytest.param(["alice", "bob"], id="two_participants"),
        pytest.param(["alice"], id="one_participant"),
        pytest.param([], id="no_participants"),
    ],
)
def test_raises_for_not_enough_participants(participants):
    with pytest.raises(NotEnoughParticipantsError):
        get_secret_santa_assignment_map(participants)


@pytest.fixture
def fresh_assignment_history():
    # This is the slight drawback to the simple storage mechanism
    # for previous secret santa maps -- we have to reach into the module
    # and modify the list in place. With a real database this fixture would
    # be e.g. "DELETE FROM secret_santa_maps".
    app_module.previous_secret_santa_assignment_maps.clear()
    yield
    app_module.previous_secret_santa_assignment_maps.clear()


_INITIAL_FAMILY = [
    "alice",
    "bob",
    "carol",
    "dave",
    "eve",
    "frank",
    "grace",
    "henry",
    "iris",
    "jack",
]
# New members join the family from time to time, it's a very welcoming bunch
_NEW_MEMBERS_BY_YEAR = {2: ["kurt"], 5: ["linda", "mike"], 8: ["nina"]}

# Some members are in immediate families and shouldn't buy for each other
_IMMEDIATE_FAMILIES = frozenset([
    frozenset(["alice", "bob"]),
    frozenset(["carol", "dave", "eve"]),
    frozenset(["frank", "grace"]),
])


def test_no_pair_repeats_within_three_year_window(fresh_assignment_history):
    family = _INITIAL_FAMILY.copy()
    all_assignments = []

    for year in range(10):
        family = family + _NEW_MEMBERS_BY_YEAR.get(year, [])
        assignment = (
            get_secret_santa_assignment_map_with_no_repeats_from_the_previous_two_years(
                family, _IMMEDIATE_FAMILIES
            )
        )
        all_assignments.append(assignment)

        # Check history constraint: no pair from the previous two years repeats
        for past in all_assignments[max(0, year - 2) : year]:
            repeated_givers = [
                giver
                for giver, recipient in assignment.items()
                if past.get(giver) == recipient
            ]
            assert not repeated_givers, (
                f"Year {year + 1} repeated pairs from a recent year: {repeated_givers}"
            )

        # Check immediate family constraint
        for giver, recipient in assignment.items():
            for unit in _IMMEDIATE_FAMILIES:
                assert not (giver in unit and recipient in unit), (
                    f"Year {year + 1}: {giver} was assigned to immediate family member {recipient}"
                )


def test_raises_for_duplicate_participants():
    with pytest.raises(DuplicateParticipantError):
        get_secret_santa_assignment_map(["alice", "bob", "carol", "dave", "alice"])

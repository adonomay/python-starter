import uuid

import pytest

import app as app_module
from app import (
    DuplicateParticipantError,
    NoValidAssignmentError,
    NotEnoughParticipantsError,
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
def test_nobody_is_own_santa(participants):
    assignments = get_secret_santa_assignment_map(participants)
    assert all(giver != recipient for giver, recipient in assignments.items())


def test_everyone_gives_and_receives():
    assignments = get_secret_santa_assignment_map(FAMILY)
    assert set(assignments.keys()) == set(FAMILY)
    assert set(assignments.values()) == set(FAMILY)


def test_previous_year_assignments_are_not_repeated():
    # Run two years and confirm no giver->recipient pair repeats
    year_1 = get_secret_santa_assignment_map(FAMILY)
    year_2 = get_secret_santa_assignment_map(
        FAMILY, previous_year_assignment_maps=[year_1]
    )
    assert not any(
        year_2.get(giver) == recipient for giver, recipient in year_1.items()
    )


def test_raises_when_history_makes_assignment_impossible():
    # With 3 participants there are only 2 derangements:
    # alice can get a gift for bob, or carol.
    # After 2 years all pairs are forbidden.
    trio = ["alice", "bob", "carol"]
    year_1 = get_secret_santa_assignment_map(trio)
    year_2 = get_secret_santa_assignment_map(
        trio, previous_year_assignment_maps=[year_1]
    )
    with pytest.raises(NoValidAssignmentError):
        get_secret_santa_assignment_map(
            trio, previous_year_assignment_maps=[year_1, year_2]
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
    app_module.previous_secret_santa_assignment_maps.clear()
    yield
    app_module.previous_secret_santa_assignment_maps.clear()


# New members join the family in years 3, 6, 7, and 9 (0-indexed), growing from 10 to 14
_INITIAL_FAMILY = ["alice", "bob", "carol", "dave", "eve", "frank", "grace", "henry", "iris", "jack"]
_NEW_MEMBERS_BY_YEAR = {2: ["kurt"], 5: ["linda", "mike"], 8: ["nina"]}


def test_no_pair_repeats_within_three_year_window(fresh_assignment_history):
    family = _INITIAL_FAMILY.copy()
    all_assignments = []

    for year in range(10):
        family = family + _NEW_MEMBERS_BY_YEAR.get(year, [])
        assignment = get_secret_santa_assignment_map_with_no_repeats_from_the_previous_two_years(family)
        all_assignments.append(assignment)

        for past in all_assignments[max(0, year - 2) : year]:
            repeated_givers = [
                giver
                for giver, recipient in assignment.items()
                if past.get(giver) == recipient
            ]
            assert not repeated_givers, (
                f"Year {year + 1} repeated pairs from a recent year: {repeated_givers}"
            )


def test_raises_for_duplicate_participants():
    with pytest.raises(DuplicateParticipantError):
        get_secret_santa_assignment_map(["alice", "bob", "carol", "dave", "alice"])

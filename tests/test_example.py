import uuid

import pytest

from app import (
    DuplicateParticipantError,
    NotEnoughParticipantsError,
    get_secret_santa_assignments,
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
    assignments = get_secret_santa_assignments(participants)
    assert all(giver != recipient for giver, recipient in assignments.items())


def test_everyone_gives_and_receives():
    assignments = get_secret_santa_assignments(FAMILY)
    assert set(assignments.keys()) == set(FAMILY)
    assert set(assignments.values()) == set(FAMILY)


def test_raises_for_two_participants():
    with pytest.raises(NotEnoughParticipantsError):
        get_secret_santa_assignments(["alice", "bob"])


def test_raises_for_one_participant():
    with pytest.raises(NotEnoughParticipantsError):
        get_secret_santa_assignments(["alice"])


def test_raises_for_no_participants():
    with pytest.raises(NotEnoughParticipantsError):
        get_secret_santa_assignments([])


def test_raises_for_duplicate_participants():
    with pytest.raises(DuplicateParticipantError):
        get_secret_santa_assignments(["alice", "bob", "alice"])

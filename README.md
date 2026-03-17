# Secret Santa

A Secret Santa implementation in Python

## Problem Description

### Part One

Imagine that every year your extended family does a "Secret Santa" gift exchange. For this gift exchange, each person draws another person’s name at random and then gets a gift for them (a person cannot be their own Secret Santa). Write a program that will choose a Secret Santa for everyone given a list of all the members of your extended family.

### Part Two

After the third year of having the Secret Santa gift exchange, you’ve heard complaints of having the same Secret Santa year after year. Modify your program so that a family member can only have the same Secret Santa at most once every 3 years.

### Part Three

As your extended family has grown, members have gotten married and/or had children. Those families usually get gifts for members of their immediate family, so it doesn’t make sense for anyone to be a Secret Santa for a member of their immediate family (spouse, parents, or children). Modify your program to take this constraint into consideration when choosing Secret Santas.

## Setup

[Install `uv`](https://docs.astral.sh/uv/#installation), then:

```bash
uv sync
```

## Usage

```bash
uv run python -c """
from app import get_secret_santa_assignment_map_with_no_repeats_from_the_previous_two_years;
for year in [1, 2, 3]:
    print(f'Year {year}')
    print(
        get_secret_santa_assignment_map_with_no_repeats_from_the_previous_two_years({'alice', 'bob', 'carol', 'dave', 'evan', 'fran'}, immediate_families=[{'bob', 'carol'}])
    )
"""
```

## Development

```bash
uv run pytest --verbose   # run tests
uv run ruff check .       # lint
uv run ruff format .      # format
```

## Thoughts

This sounds like a math puzzle -- shuffle a list with no overlaps in the resulting permutation. Googling around, the term for this is a ["derangement of the list"](https://mathworld.wolfram.com/Derangement.html).

Two implementation approaches come to mind:

* come up with an algorithm that reorders the list into a derangement, somewhat deterministically, or
* shuffle at random and confirm there are no overlaps

Since part two asks us to avoid recurrence, randomness would be nice. Looking into permutation statistics, it turns out the probability that a random shuffle is a derangement very quickly converges to 1/e as n grows. This supports taking and testing random permutations -- as the work to shuffle and check grows (as n grows), the number of permutations we'll have to check stays constant and manageable.

The code will stick close to the domain; while this is a neat generalizable math problem, the code is more readable and understandable the better it expresses the domain. So `giver` and `recipient` rather than `x` and `y`.

Another goal is to compose pieces of core functionality, rather than wrap everything up (parts 1, 2, and 3) into a God function that takes many parameters and takes care of everything. As a code reader, reviewer, maintainer, enhancer, debugger, etc., I'd much rather deal with one of these concepts at a time.

## Assumptions

* Family members are unique! Nobody can enter the Secret Santa twice, buy two gifts, and get two gifts.

* Secret Santa needs at least 3 family members to play. 0 and 1 don't make sense; 2 is not Secret.

* Part 2 tightens this restriction: in a family of three, there are only two derangements, so the third year, everyone has a repeat recipient.

* Part 2 requires storing the past two years' results. Since the problem does not require persistent storage, I plan to keep it simple and just use in-memory storage, assuming a (very) long-running process.

#### Many users at the same time

"Your application may be viewed by many users at the same time" has some room for interpretation. Does this mean many people might call `who_is_my_secret_santa(family_members, me, year)` and expect to get a consistent answer? IE caching the result by year and family members in a database?

From Part 1, a reasonable output is `{secret_santa: recipient, secret_santa: recipient, ...}`. This output shape is more natural than `{recipient: secret_santa, ...}` for the domain question "who do I get a gift for". For now, I'm interpreting the problem statement as "your program should return a data structure that each player can use to see who they're buying for." A very simple wrapper that returns `assignments[your_name]` could provide this individual perspective over the whole map.

#### Immediate family

Part 3 allows for several interpretations of "immediate family." The simplest is once you have children of your own, your immediate family changes, immediately (🥁), and your parents (now grandparents) don't count as immediate family for you any more. I'll go with that for implementation. You could argue that your parents are still your parents, and your siblings are still your siblings, but a) my parents don't get individual presents for their siblings anymore and b) this gets into graph data-structure territory pretty quickly.

The most general structure would be to provide all direct-gift-giving relationships as a big set. For example, I get a gift for my grandmother, but we're not immediate family. Or my aunt and uncle get me a gift this year for some life milestone, and so want to avoid getting me for Secret Santa. The immediate family constraint maps neatly onto this structure:
```python
family_gift_giving_relationship_sets = [itertools.permutations(family, 2) for family in families]
direct_gift_giving_relationsip_set = itertools.chain.from_iterable(family_gift_giving_relationship_sets)
```

## Functions

* Part 1 is implemented in `get_secret_santa_assignment_map`
* Part 2 is implemented in `get_secret_santa_assignment_map_with_no_repeats_from_the_previous_two_years`
* Part 3 is implemented in `get_secret_santa_assignment_map_with_no_repeats_from_the_previous_two_years` by passing a list of immediate family sets

## Next steps

A few improvements stand out, if the scope was warranted:

### Long-running or family-constrained Secret Santas

The random-shuffle-and-validate approach is not robust to spicy parameter edge cases, generated by the same-recipient-avoidance and immediate family restrictions. If we had a family of 25 that never changed, and ran Secret Santa for 24 years, and wanted to avoid all repeat pairings, in theory each person should get a chance to give a gift to each other person. Kind of a gigantic bi-directional round-robin.

By year 24, there's only one valid derangement left, out of a total set of !25 (25 subfactorial):

$$\!n=n!\sum_{k=0}^n \frac{(-1)^k}{k!} $$

This evaluates to 5.7 * 10^24 (yikes). Finding that last valid derangement with `random.shuffle()` would take a ridiculously long time.

This edge is more realistically approached by Secret Santas that are tightly constrained by immediate families, as immediate family prohibitions restrict the parameter space very quickly. With five participants and one couple, the members of the couple only have three valid assignments, so by year 3, only one derangement out of 44 is still valid.

For these cases, a more iterative approach might be warranted. We could, for example, tick through the list of participants, and for each, randomly choose a recipient from the list of valid assignments remaining for that person. There's a lot more complexity for the code to maintain here, and it may involve backtracking.

### Mirror-image maps

Interestingly, you can generate a valid Secret Santa map for year 2 by reversing the year 1 map: `{recipient: giver for giver, recipient in year_1_map.items()}`. So you could shortcut the "no overlaps" function by checking if last year and the year before are mirror images, and returning `mirror_image_of(last_year_map)` if not. After a few iterations of this, people would pick up on it, and you'd lose the Secret-ness. So it's not super practical, but neat.

### Data storage

Moving from a toy module-import-time list to a real database would let this be used by multiple families. We could store the maps by extended family and year, and move "which pairings should be avoided" from a parameter to a query. In practice, something like SQLite or Redis backed by local file storage would be fine here, to keep it as simple as possible.

### More convenient entry-point parameterization

Submitting one person's name twice is a bit tedious. It might be more convenient to say `get_secret_santa_pairs([{"alan", "betty"}, "charlie", ...])`, passing a list of family sets or individuals, so the caller can group people into families as they go. Or splitting into two parameters, `families` and `individuals`, to avoid type detection in the function itself (generally a source of brittleness).

### Generalizing "immediate families"

The problem identifies a common grouping of "people who get each other gifts directly and so want to avoid getting each other in Secret Santa," but it is quite specific and not inclusive of all conceivable family gift giving traditions. For example, maybe I get a gift for my grandmother, but we're not immediate family. Or my parents get a gift for my cousin for some life milestone, and so want to avoid getting that cousin for Secret Santa.

The most general structure would be to provide all direct-gift-giving relationships as a big set of (giver, recipient) tuples. The immediate family constraint can be mapped onto this structure:
```python
immediate_family_gift_giving_relationships = [itertools.permutations(family, 2) for family in families]
```
And it supports any arbitrary set of gift giving relationships (symmetrical or not). This feels like a better, more general representation of the domain than the "immediate families" assumption, so would be high on my improvements list.

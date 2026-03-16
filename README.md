# python-starter

A Python starter project using [uv](https://docs.astral.sh/uv/) and [ruff](https://docs.astral.sh/ruff/).

## Problem Description

### Preface

There are many many different ways to solve this problem. What we are looking for is good code and good software design (it’s up to you to decide what that is). We expect this will take you somewhere around 2-4 hours to complete, so we aren’t expecting “perfect” code (if there is such a thing). If you find yourself stuck or spending too much time on the problem, send us what you have with an explanation of what you planned on doing for the rest of your solution. 

Here are a few things to keep in mind:

Your code should be easily readable, commented, and maintainable.

If you need to store data, using an in memory “database” is OK (simple Collections are fine), though you may choose to do something different.

Your application may be viewed by many users at the same time.

Include unit tests to validate your application’s functionality (edge cases, normal operation, etc). You don’t need 100% code coverage.

Feel free to use any build tools and/or libraries you are comfortable with. Please document how to build/run your solution.

Please upload your solution to GitHub as a public repository and send us the link, or invite us to a private repo if you’d prefer.

### Problem Parts

#### Part One

Imagine that every year your extended family does a "Secret Santa" gift exchange. For this gift exchange, each person draws another person’s name at random and then gets a gift for them (a person cannot be their own Secret Santa). Write a program that will choose a Secret Santa for everyone given a list of all the members of your extended family.

#### Part Two

After the third year of having the Secret Santa gift exchange, you’ve heard complaints of having the same Secret Santa year after year. Modify your program so that a family member can only have the same Secret Santa at most once every 3 years.

#### Part Three

As your extended family has grown, members have gotten married and/or had children. Those families usually get gifts for members of their immediate family, so it doesn’t make sense for anyone to be a Secret Santa for a member of their immediate family (spouse, parents, or children). Modify your program to take this constraint into consideration when choosing Secret Santas.

## Thoughts

This sounds like a math puzzle -- shuffle a list with no overlaps in the resulting permutation. Googling around, the term for this is a ["derangement"](https://mathworld.wolfram.com/Derangement.html) of the list.

Two implementation approaches come to mind:
* come up with an algorithm that reorders the list into a derangement, or
* just shuffle at random and confirm there are no overlaps

Since part two asks us to avoid recurrence, randomness would be nice. Looking into permutation statistics, it turns out the probability that a random shuffle is a derangement very quickly converges to 1/e as n grows. This is very cool, and supports taking and testing random permutations -- as the work to shuffle and check grows (as n grows), the number of permutations we'll have to check stays manageable.

The code will stick close to the domain; while this is a neat generalizable math problem, the code is more readable and understandable the better it expresses the domain. So `giver` and `recipient` rather than `a` and `b`.

Generally, keeping storage separate from the core algorithm is nice. It makes the code more testable.

## Assumptions

* Family members are unique! Nobody can enter the Secret Santa twice, buy two gifts, and get two gifts.

* Secret Santa needs at least 3 family members to play. 0 and 1 don't make sense; 2 is not Secret.

* Part 2 tightens this restriction: in a family of three, there are only two derangements.

* Part 2 requires storing the past two years' results. Since the problem does not require persistent storage, I plan to keep it simple and just use in-memory storage, assuming a (very) long running process. Given the life span of some of my browser tabs and terminal tabs, this is not out of the question.

* "Your application may be viewed by many users at the same time" -- this is interesting. Does this mean many people might call `who_is_my_secret_santa(family_members, me, year)` and expect to get a consistent answer? IE caching the result by year and family members? From Part 1 it sounds like the output is `{secret_santa: recipient, secret_santa: recipient, ...}`. This output shape is more natural than `{recipient: secret_santa, ...}` for the domain question "who do I get a gift for".

## Setup

```bash
uv sync
```

## Usage

```bash
uv run python -c "from app import add; print(add(1, 2))"
```

## Development

```bash
uv run pytest          # run tests
uv run ruff check .    # lint
uv run ruff format .   # format
```

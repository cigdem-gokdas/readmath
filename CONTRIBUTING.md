# Contributing to readmath

Trying it and writing down what went wrong is as useful as code.

## Where help is wanted

- [Check the README dataset by hand](https://github.com/cigdem-gokdas/readmath/issues/1) · a good first one
- [Take screenshots with Firefox](https://github.com/cigdem-gokdas/readmath/issues/2)

The current list: [help wanted](https://github.com/cigdem-gokdas/readmath/issues?q=is%3Aopen+label%3A%22help+wanted%22). Something else is welcome too; for a big change open an issue first.

## Set up and test

```bash
python3 -m unittest discover tests     # Python 3.10 or newer, nothing to install
```

The same checks run on every pull request.

## Please keep to this

- The standard library only. That is why it runs everywhere.
- Every picture needs a light, a dark and a phone version, and an alt text that carries the same facts.
- A README must not say what the GitHub page already shows.
- Small pull requests, one thing each. Say what you tried and what you saw.
- Written with AI? Fine, if you ran it and can explain it.

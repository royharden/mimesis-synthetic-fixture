# Mimesis synthetic retrieval fixture

Generate reproducible synthetic English word records for retrieval evaluation. The fixture produces input data only. It requires no account, service, model calls, or real user data.

## Generate a fixture

With Python 3.10 or later, create a virtual environment, activate it, and run the following. Installation fetches the two pinned dependencies. Fixture generation and verification can run offline after setup.

```sh
python -m pip install --no-deps -r requirements.txt
python fixture.py --seed 42 --count 3 --locale en
```

The output is an ordered JSON list. Each record contains a sequential ID such as `doc-0001` and exactly three words in generated order. Repeated words are retained. Count accepts integers from 0 through 100, and zero returns an empty list. Negative integer seeds are accepted. The CLI requires all three flags, and the Python API defaults to `locale="en"`.

The same configuration produces the same records with the pinned package and verified runtime. The original run used Python 3.11.3. Synthetic words can coincidentally resemble real information.

## Verify the pinned dependency and run the tests

Prepare a clean Mimesis checkout at tag `v21.0.0` and commit `564279560bc29e7b2ef9a90272ddc44214461bd3`. Set `MIMESIS_SOURCE` to its path.

```sh
git clone https://github.com/lk-geimfari/mimesis.git mimesis-reference
git -C mimesis-reference checkout --detach 564279560bc29e7b2ef9a90272ddc44214461bd3
export MIMESIS_SOURCE="$(pwd)/mimesis-reference"
python -B verify_source.py
python -B -m unittest -v test_fixture
```

In PowerShell, set the path with `$env:MIMESIS_SOURCE = (Resolve-Path ./mimesis-reference).Path`. The verifier checks the installed packages' metadata and compares the 380 expected Mimesis files with the pinned tree before the test module imports Mimesis. It compares the 308 JSON files by value because the pinned release workflow minifies them.

## Dependencies

- [Mimesis 21.0.0](https://pypi.org/project/mimesis/21.0.0/) uses the [MIT license](https://github.com/lk-geimfari/mimesis/blob/564279560bc29e7b2ef9a90272ddc44214461bd3/LICENSE).
- [Typing Extensions 4.15.0](https://pypi.org/project/typing-extensions/4.15.0/) uses the PSF-2.0 license. It supplies a runtime import used by this Mimesis release.

The dependency distributions carry their original notices. Install them separately using the pinned requirements.

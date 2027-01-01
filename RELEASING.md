# Releasing pyzxing

PyZXing releases use two source commits intentionally. The first freezes and
builds the Java Runner. The second records the promoted Runner's exact filename,
SHA-256, and source commit in the Python package without changing the Java tree.
The final tag is created only after both phases are complete.

## One-time PyPI setup

Configure a PyPI Trusted Publisher for the `pyzxing` project with:

- Owner: `ChenjieXu`
- Repository: `pyzxing`
- Workflow: `ci-cd.yml`
- Environment: `pypi`

The workflow uses OIDC and does not require a stored PyPI API token.

## 1. Freeze the Runner source

Update the version, ZXing dependency, Java tests, fixtures, Maven Wrapper, and
Runner implementation. Pin Maven, Maven plugins, and all Java dependencies.
Even a Python-only release needs its own Runner. Synchronize the new version
in `pyzxing/__version__.py`, the Maven project, `pyzxing/config.py` and
`conda-recipe/meta.yaml`, including both Runner filenames. Set the two
Runner digests to 64 zeros and both source commits to empty strings.
Never reuse a published checksum for a new filename. Run the following
from a clean source tree with the development dependencies installed:

```bash
python scripts/verify_version_sync.py --allow-placeholders
./mvnw -f java-runner/pom.xml clean verify
RUNNER_NAME=$(python scripts/verify_version_sync.py --allow-placeholders --print-runner-filename)
export PYZXING_TEST_JAR="$PWD/java-runner/target/$RUNNER_NAME"
python scripts/replay_regressions.py --jar "$PYZXING_TEST_JAR" --write
python scripts/verify_release_evidence.py --allow-unfinalized-runner --jar "$PYZXING_TEST_JAR"
python -m pytest tests/ -v
python -m ruff check .
git diff --check
```

Review and commit the generated `reports/runner-<version>.json` with the
release-candidate source. This local evidence does not authorize publication.
Push the candidate branch. Record its full commit SHA:

```bash
RUNNER_SOURCE_COMMIT=$(git rev-parse HEAD)
test "${#RUNNER_SOURCE_COMMIT}" -eq 40
```

From this point until the release is published, do not change `java-runner/`,
`.mvn/`, `mvnw`, or `mvnw.cmd`. A required change to any of these paths
invalidates the prepared artifact and restarts this phase.

## 2. Prepare the canonical Runner

Use the workflow on the default branch. The one-time
[bootstrap procedure](https://github.com/ChenjieXu/pyzxing/blob/v1.2.2/RELEASING.md#2-prepare-the-canonical-runner)
is retained with the historical release. Start a normal preparation with
the frozen full commit SHA and the package version from that checkout.

```bash
VERSION=$(python -c "import runpy; print(runpy.run_path('pyzxing/__version__.py')['__version__'])")
RELEASE_TAG="v$VERSION"
gh workflow run prepare-runner.yml \
  -f source_commit="$RUNNER_SOURCE_COMMIT" \
  -f release_tag="$RELEASE_TAG"
```

Both trigger paths build the same source twice in clean jobs. The dispatch-only
promotion requires both JARs and checksum files to be byte-identical. Any
difference fails the workflow; there is no canonical-build-1 fallback and no
draft asset is promoted. A successful dispatch promotion records only
`reproducible=true`.

The dispatch-only promotion creates or updates a staging-only draft release named
`runner-assets-<RELEASE_TAG>-<RUNNER_SOURCE_COMMIT>`. Its staging tag points to the
frozen Runner source commit; the final release tag is deliberately not created
at this phase. The staging draft contains:

- `pyzxing-runner-<pyzxing>-zxing-<zxing>.jar`
- the matching `.jar.sha256`
- `runner-source-commit.txt`
- `runner-reproducibility.txt`

Do not rename or manually rebuild these assets. Preparation never uses
`--clobber`: an existing canonical asset must have the same GitHub SHA-256
digest and downloaded bytes, a missing asset is uploaded without replacement,
and a duplicate, mismatch, public staging release, or unexpected fifth asset
fails closed. If a concurrent upload wins, the losing run fails instead of
replacing it; inspect the draft and rerun.

## 3. Record canonical asset metadata

Download the draft assets and verify the checksum locally:

```bash
PREPARED_RELEASE_TAG="runner-assets-$RELEASE_TAG-$RUNNER_SOURCE_COMMIT"
mkdir .release-runner
gh release download "$PREPARED_RELEASE_TAG" --dir .release-runner \
  --pattern '*.jar' \
  --pattern '*.jar.sha256' \
  --pattern 'runner-source-commit.txt' \
  --pattern 'runner-reproducibility.txt'
python scripts/export_test_runner.py .release-runner
```

Commit the canonical filename, SHA-256, release version, ZXing version, and
`RUNNER_SOURCE_COMMIT` in `pyzxing/config.py`. Update
`pyzxing/__version__.py`, `CHANGELOG.md`, and `conda-recipe/meta.yaml` to the
same package version. This metadata commit must not alter the frozen Java paths.
The conda recipe must repeat the canonical filename, SHA-256, source commit,
Runner version, and ZXing version exactly; it must not retain the pre-release
zero-SHA/empty-commit placeholders.

Verify the final source against the promoted draft assets:

```bash
RUNNER_JAR=$(find .release-runner -maxdepth 1 -name '*.jar' -type f -print -quit)
python scripts/verify_runner_release.py \
  --jar "$RUNNER_JAR" \
  --checksum "$RUNNER_JAR.sha256" \
  --source-commit .release-runner/runner-source-commit.txt \
  --reproducibility .release-runner/runner-reproducibility.txt \
  --release-tag "$RELEASE_TAG"
python scripts/verify_version_sync.py
git diff --exit-code "$RUNNER_SOURCE_COMMIT" HEAD -- java-runner .mvn mvnw mvnw.cmd
```

## 4. Verify and merge the final release branch

Keep the historical issue reports and grayscale corpus unchanged. The
current `reports/runner-<version>.json` records results from the new JAR.
Check the original reports and replay the GB18030 fixture and the 192 QR
images with the promoted binary.

```bash
python scripts/verify_release_evidence.py --historical
python scripts/replay_regressions.py --jar "$RUNNER_JAR"
python scripts/verify_release_evidence.py --jar "$RUNNER_JAR"
```

During development, use `--allow-unfinalized-runner` only for the evidence
verifier. If the promoted JAR has different bytes, verify its provenance,
inspect the replay results, then run the replay with `--write` to record
the new digest and review the diff. Never use placeholder flags for a release.
Keep #35 marked as needing a reproducer until reliable labels are available.

Run all release gates before creating the tag:

```bash
PYZXING_TEST_JAR="$RUNNER_JAR" python -m pytest tests/ -v
PYZXING_TEST_JAR="$RUNNER_JAR" python -m pytest tests/ -q --cov=pyzxing --cov-report=term-missing
python scripts/verify_version_sync.py
python scripts/verify_release_evidence.py --jar "$RUNNER_JAR"
python -m ruff check .
python -m build
python -m twine check dist/*
actionlint .github/workflows/*.yml
zizmor .github/workflows/*.yml
git diff --check
```

Install both distributions into clean environments and perform a real decode
with Java 17 and the canonical JAR. Freeze `scripts/pyinstaller_smoke.py` with
that explicit JAR and run the resulting one-file executable. Confirm the #34
and #38 reports before writing issue comments.

Merge the release pull request into the default branch with GitHub's normal
**Create a merge commit** method. Squash merging and rebasing are prohibited
for a release because they discard the frozen Runner commit identity. The
final release commit must be the preserved-history default-branch merge commit,
and `RUNNER_SOURCE_COMMIT` must remain its ancestor:

```bash
DEFAULT_BRANCH=$(gh repo view --json defaultBranchRef --jq .defaultBranchRef.name)
git fetch origin "$DEFAULT_BRANCH" --tags
FINAL_COMMIT=$(git rev-parse "origin/$DEFAULT_BRANCH")
test "$(git rev-list --parents -n 1 "$FINAL_COMMIT" | wc -w)" -ge 3
git merge-base --is-ancestor "$RUNNER_SOURCE_COMMIT" "$FINAL_COMMIT"
```

Wait for the complete **CI/CD Pipeline** run triggered by the default-branch
`push` event for that exact merge SHA. A successful PR run is not sufficient:

```bash
PUSH_RUN_ID=$(gh run list \
  --workflow ci-cd.yml \
  --event push \
  --branch "$DEFAULT_BRANCH" \
  --commit "$FINAL_COMMIT" \
  --limit 1 \
  --json databaseId \
  --jq '.[0].databaseId')
test -n "$PUSH_RUN_ID"
gh run watch "$PUSH_RUN_ID" --exit-status
gh run view "$PUSH_RUN_ID" \
  --json conclusion,event,headBranch,headSha,status,workflowName > final-push-ci.json
jq -e --arg branch "$DEFAULT_BRANCH" --arg sha "$FINAL_COMMIT" '
  .headSha == $sha and
  .headBranch == $branch and
  .event == "push" and
  .status == "completed" and
  .conclusion == "success" and
  .workflowName == "CI/CD Pipeline"
' final-push-ci.json
```

Do not create the release tag or dispatch publication before this exact push
run succeeds. `publish-release.yml` independently queries Actions with
`actions:read` and fails closed if it cannot prove the same result.

## 5. Tag and publish the prepared release

Configure a repository tag ruleset matching release tags such as `v*`: restrict
creation to release maintainers and block tag updates, force-moves, and
deletions. Require signed tags where repository policy supports them.
Confirm repository immutable releases are enabled before dispatching
publication:

```bash
test "$(gh api repos/ChenjieXu/pyzxing/immutable-releases --jq .enabled)" = "true"
```

Create the final tag at the already-verified default-branch merge commit, then
dispatch the guarded publication workflow:

```bash
DEFAULT_BRANCH=$(gh repo view --json defaultBranchRef --jq .defaultBranchRef.name)
git fetch origin "$DEFAULT_BRANCH" --tags
test "$(git rev-parse "origin/$DEFAULT_BRANCH")" = "$FINAL_COMMIT"
git tag -a "$RELEASE_TAG" "$FINAL_COMMIT" -m "Release $VERSION"
git push origin "$RELEASE_TAG"
test "$(git rev-parse "$RELEASE_TAG^{commit}")" = "$FINAL_COMMIT"
gh workflow run publish-release.yml \
  -f final_commit="$FINAL_COMMIT" \
  -f release_tag="$RELEASE_TAG"
```

Do not publish or retag the staging draft manually. `publish-release.yml` first
derives its exact staging tag from the committed `RUNNER_SOURCE_COMMIT`, then
verifies that the final tag points to the requested preserved-history merge
commit on the default branch, that exact commit has a completed successful
push-triggered **CI/CD Pipeline** run, strict Config/conda metadata contains no
placeholders, the canonical staging assets and their provenance match, the Java
tree is frozen, the issue evidence is committed, and all
Java/Python/build/PyInstaller gates pass. The same read-only
verification job then copies the committed recipe into the runner temporary
directory, changes only its repository path and canonical asset URL to local
`file://` sources, and retains the committed `fn` and SHA-256 fields. It builds
the package, runs the recipe test, installs it into a clean conda environment,
and decodes with default `BarCodeReader()` through `$CONDA_PREFIX`. The
committed recipe is never mutated. It also builds the wheel and sdist with a
commit-derived `SOURCE_DATE_EPOCH`, runs Twine checks, installs each into a clean
environment, performs a real decode with the canonical JAR, and preserves those
exact two files as a same-run workflow artifact.

Only after every read-only gate succeeds does a separate write-permission job
re-fetch the immutable final tag and current default branch, create or safely
recover the final-tag draft, and fill the exact six-asset set: four canonical
Runner/provenance files plus that verified wheel and sdist. Existing same-name
assets must match both GitHub's SHA-256 digest and downloaded bytes; missing
draft assets are uploaded without replacement. The job then re-fetches the tag
and branch, re-reads all six digests, and downloads and compares all six files
again immediately before flipping the draft to public. Public visibility
therefore cannot precede provenance, distribution-install, or actual
conda-package gates.

The workflow is safely idempotent. If a run stops before publication, rerun it
with the same `final_commit` and `release_tag`; do not move the final or staging
tag, and do not replace Runner, provenance, wheel, or sdist assets. A partially
created final draft is recoverable only when every existing release asset is
byte-identical; missing
draft assets are copied from the verified staging and same-run distribution
artifacts. If a concurrent upload wins, the workflow fails rather than
overwriting it, and a fresh rerun validates the winner. If the first run
published successfully but the caller lost its result, the rerun revalidates
the exact tag, default-branch ancestry, Runner source, reproducibility proof,
and all six asset hashes, then exits successfully without publishing again. An
already-public immutable release with any missing asset, identity difference,
or hash difference fails closed. Keep the staging draft present and unchanged
as part of this recovery record. On an already-public rerun, the read-only job
still performs an independent source build, but it forwards the existing
digest-verified immutable wheel and sdist to the write job; build-tool drift
therefore cannot replace or falsely redefine the published bytes.

Repository immutable releases must be enabled before publication. Once the
draft becomes public, GitHub protects the final tag and all six assets from
updates or deletion. The publication workflow fails closed by querying this
repository setting again before creating the final draft, before each missing
asset upload, and immediately before making the draft public.

Configure the repository Actions secret `IMMUTABLE_RELEASES_TOKEN` for these
three read-only checks. It must be scoped only to this repository and supplied
by either a GitHub App installation token or a fine-grained personal access
token with **Administration: read**. This read-only secret does not need
**Contents** permission; final Release creation, asset upload, and publication
continue to use the workflow's short-lived `github.token`.

The `release: published` workflow then:

1. downloads the already-promoted Runner, checksum, source commit, and
   reproducibility proof;
2. verifies the committed configuration and frozen Java tree;
3. runs the Python matrix and an independent source-build verification using
   the canonical Runner, without treating rebuilt distributions as publishable;
4. builds the conda recipe and decodes through default `BarCodeReader()` using
   the checksum-verified `$CONDA_PREFIX/share/pyzxing/runner` copy;
5. downloads the already-immutable wheel and sdist, verifies GitHub digests,
   Twine metadata, clean installs, and real decodes, and preserves those exact
   bytes as a workflow artifact;
6. publishes that artifact to PyPI without rebuilding or replacing GitHub
   assets. A rerun uses the official publisher's `skip-existing` mode only after
   re-verifying the immutable GitHub bytes, so an already completed upload does
   not make the workflow fail or trigger a second publication.

There is no post-tag source or release-asset mutation. Release CI never replaces
the canonical Runner, wheel, or sdist with a rebuild.

## 6. Post-publication checks

The read-only `verify-pypi` job follows the upload, including on reruns that
skip existing files. It compares both public PyPI digests with the immutable
GitHub distributions, rejects yanked files, and installs the hash-pinned
public wheel. Outside the checkout, an empty home directory forces the first
decode to fetch the Runner. The Code 39 fixture must decode to `TEST-SHEET`
and `doctor` must report a ready cache.

A failure here can occur **after publication**. Check the public files before
retrying. For a local comparison, download the tag's original wheel and sdist
into an empty directory and run `python scripts/verify_pypi.py v1.3.0 dist`
with the matching tag and directory. If the index is still propagating or
GitHub was unavailable, retry the failed verification job. If hashes differ,
stop and investigate the release provenance. Never replace a published file.

Post issue resolutions only with the final version and recorded evidence:

- Close correctness/documentation issues only after their release fixtures pass.
- For #34, distinguish lossless BYTE-segment preservation from no-ECI text
  inference and show the explicit `GB18030` result.
- For #38, report default and opt-in results separately. Test results on
  reconstructed images do not guarantee recognition in camera scenes.
- Keep #43 open until every claimed GS1 DataBar variant has a redistributable
  fixture and asserted payload.
- Keep image-quality or DataMatrix reports open as `needs-repro` when a failing redistributable sample is unavailable.
- Treat QR generation as out of scope and point users to Segno.
- Distinguish the sampled webcam demo from tested hardware support.

## 7. Update conda-forge

The upstream workflow never uploads directly to the `conda-forge` channel.
The local recipe tests the promoted Runner. Its Python and OpenJDK constraints
can differ from the published feedstock. Check the actual package metadata
and test the default reader before updating installation guidance.

After PyPI and the canonical GitHub assets are
available, update
[`conda-forge/pyzxing-feedstock`](https://github.com/conda-forge/pyzxing-feedstock)
with the new version, PyPI sdist SHA-256, the canonical JAR source/checksum,
Python dependencies, OpenJDK 17 runtime, and the same explicit-JAR clean-install
decode test. Feedstock CI owns the official Conda build and publication.

Once the build is visible, follow the [conda setup](docs/installation.rst)
in a new environment outside the checkout. Record the channel, build string,
architecture, Python and Java versions. With an empty user cache, require
`doctor --json` to report `source=installed` and check the bundled QR sample
through the default reader. An explicit JAR test alone can hide a missing
package asset.

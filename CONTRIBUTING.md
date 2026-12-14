# Contributing to the wiki

Pull requests are welcome, from people and from AI agents: a page that is wrong, unclear or out of date is a bug. An issue that names the page and what it gets wrong is just as useful; the organisation's issue templates ask for what helps.

## Set up

Python 3 for the checks. To see the site as GitHub Pages builds it, Jekyll with the `github-pages` gem is optional: CI builds it on every pull request.

```sh
git clone https://github.com/Open-Heavy-Machinery/open-wiki.git && cd open-wiki
python3 tools/check_wiki.py
```

## Checks before a pull request

CI runs both on each push ([`.github/workflows/check.yml`](.github/workflows/check.yml)).

| # | What | Run it locally | CI job |
|---|---|---|---|
| 1 | Every relative link and anchor resolves; every link into another repository names a tag or a full commit SHA; no page carries a local path, a machine name or a serial number; every page has its "Check yourself" and its "Sources" | `python3 tools/check_wiki.py` | `links, privacy, structure` |
| 2 | The site builds as GitHub Pages builds it, every page becomes HTML, and no link still points to a `.md` file | `bundle exec jekyll build` with the `github-pages` gem, or let CI do it | `the site builds as GitHub Pages builds it` |

Read the page you changed on the built site, or in the pull request's preview of the Markdown: the checks see links, not sentences.

## Rules of this wiki

1. **It explains; it does not specify.** Every format, protocol and number has one home, in the repository that owns it; a page links to it there. Where a page and a repository disagree, the repository is right, and the page has a bug.
2. **Links into the repositories are pinned** to a release tag, or to a full commit SHA when the text cited is not in a tag yet, so a page keeps describing the code it was written against.
3. **Every figure is checked against its source** before it is written: copied from the measurement, the release or the file that holds it, never from memory or another page.
4. **Written for someone who does not know the projects.** One idea per page, the project's own examples, and the words in the [glossary](glossary.md).
5. **Every page ends with "Check yourself"**, a few questions with their answers folded, and a **Sources** line that names the documents and pull requests it relies on.
6. **No private data:** no local paths, machine names, serial numbers or personal details.
7. **Nothing stronger than the code.** What does not exist yet is marked *(planned)*.
8. **A change in a repository that makes a page stale** is named in that repository's pull request; the page is brought up to date in a pull request here.

## Pull requests

- **Description**, in English, with the organisation's template: what changes, the checks above with their results, and the figures you checked with their sources.
- **Commits** in English, in the repository's style. If an AI agent helped, say so with an `Assisted by:` trailer naming it.
- **Ready for review** only once CI is green on the last commit.

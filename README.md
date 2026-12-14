# Runbook Library

Validate, search, and render incident response runbooks from local JSON files. The tool displays instructions and expected observations; it does not execute them. Requires Python 3.10+.

```text
python runbooks.py validate
python runbooks.py search "disk capacity" --service storage
python runbooks.py show disk-capacity
```

The search ranks hits in titles and tags above symptoms and steps and requires every search term to appear. Pass `--library MY_DIRECTORY` before the subcommand to use your own runbooks. Each step includes what to do and what to expect. The schema requires symptom, prerequisite and escalation information, and catches duplicate IDs. Invalid input exits with status 2. A search with no results returns an empty list.

## Exercise

Copy the example files into a new library. Add a runbook for slow queries with a unique ID, run validation, and verify that searching for two relevant terms finds it. Delete an expected outcome and check that validation catches the missing field.

```text
python -m unittest discover -v
```

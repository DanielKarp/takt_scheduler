
# station clockface schedules

A minimal scheduler that runs tasks defined in a YAML timetable.

Features

- Small, single-file entrypoint: [main.py](main.py)
- Schedule and tasks defined in [timetable.yaml](timetable.yaml)

Quickstart

1. Install dependencies with uv.
2. Edit [timetable.yaml](timetable.yaml) to configure schedules and commands; see the existing file for an example.
3. Run the scheduler:

```bash
python main.py
```

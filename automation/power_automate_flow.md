# Weekly exception email (design only, not built or tested)

Put `output/exceptions.csv` in a OneDrive or SharePoint folder, then build a scheduled cloud flow.

| Step | Action | Setting |
|---|---|---|
| 1 | Recurrence | Weekly, Monday 7:00, Sydney time |
| 2 | Get file content | `exceptions.csv`, returned as text |
| 3 | Compose `lines` | `split(replace(body('Get_file_content'), decodeUriComponent('%0D'), ''), decodeUriComponent('%0A'))` |
| 4 | Filter array | From `skip(outputs('lines'), 1)`, keep items where `length(item())` is greater than 0 |
| 5 | Select | Map Month, Base, Fleet, Sick rate, Overtime, Uncovered to `split(item(), ',')[0]` to `[5]` |
| 6 | Condition | `length(body('Filter_array'))` is greater than 0 |
| 7 | Create HTML table | From the Select output |
| 8 | Send an email (V2) | To the planning leads; subject includes the data month |

If the file is missing or a step fails, add a parallel branch (run after: failed) that emails the flow owner,
so that silence is never mistaken for "no exceptions".

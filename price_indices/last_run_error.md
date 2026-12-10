```
Traceback (most recent call last):
  File "/home/runner/work/EDB-ID-Data/EDB-ID-Data/.github/scripts/run_price_indices.py", line 3, in <module>
    runpy.run_path(".github/scripts/update_price_indices.py", run_name="__main__")
  File "<frozen runpy>", line 287, in run_path
  File "<frozen runpy>", line 98, in _run_module_code
  File "<frozen runpy>", line 88, in _run_code
  File ".github/scripts/update_price_indices.py", line 57, in <module>
    rows.append((ref, desc, r["Period"], float(r["Data_value"]))); got += 1
                                         ^^^^^^^^^^^^^^^^^^^^^^
ValueError: could not convert string to float: 'NA'

```

# E1 measurements

Run [53174408166-1](https://github.com/ManethonSega/Xel-3D-Studio-Experimental/actions/runs/53174408166) on commit `bba56d1e1b77e27f8b1762f58ab53f413a4f8fae`. The two measurement jobs reported **failure**.


## Incomplete run

See the job logs and retained partial results.

~~~
Traceback (most recent call last):
  File "/home/runner/work/Xel-3D-Studio-Experimental/Xel-3D-Studio-Experimental/e1/report.py", line 22, in <module>
    host=read(p/'host.json')
         ^^^^^^^^^^^^^^^^^^^
  File "/home/runner/work/Xel-3D-Studio-Experimental/Xel-3D-Studio-Experimental/e1/report.py", line 7, in read
    def read(p): return json.loads(p.read_text(encoding='utf8'))
                                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/lib/python3.12/pathlib.py", line 1029, in read_text
    with self.open(mode='r', encoding=encoding, errors=errors) as f:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/lib/python3.12/pathlib.py", line 1015, in open
    return io.open(self, mode, buffering, encoding, errors, newline)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
FileNotFoundError: [Errno 2] No such file or directory: 'results/53174408166-1/E1-ubuntu-24.04/host.json'

~~~

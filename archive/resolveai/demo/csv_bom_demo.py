"""A reproducible CSV failure/fix for the Case Learning Replay demonstration.

Run with Python 3. Uses only the standard library and a temporary file.
This controlled fixture is not a measured result from a real college lab.
"""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory


def demonstrate():
    with TemporaryDirectory(prefix='resolveai-csv-') as folder:
        path=Path(folder)/'marks.csv'
        path.write_text('name,mark\nDemo Student,84\n',encoding='utf-8-sig')
        with path.open(encoding='utf-8',newline='') as f:
            reader=csv.DictReader(f)
            print('Before: headers =',repr(reader.fieldnames))
            try:
                next(reader)['name']
            except KeyError as exc:
                print('Reproduced: KeyError',repr(exc.args[0]))
            else:
                raise AssertionError('Expected the BOM header mismatch')
        with path.open(encoding='utf-8-sig',newline='') as f:
            reader=csv.DictReader(f)
            print('After: headers =',repr(reader.fieldnames))
            row=next(reader)
            assert row['name']=='Demo Student' and row['mark']=='84'
            print('Verified: name and mark are readable after utf-8-sig decoding.')


if __name__=='__main__':
    demonstrate()

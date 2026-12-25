"""Florence-2 with a memory, for practice shelves only. The tool itself does not use this.

It keeps every answer Florence-2 gives. When the rules change, the same shelves can be checked again
at once, and Florence-2 is only asked what it was never asked before. It is not even started if
nothing is new.
"""

import hashlib
import os
import pickle
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scanner'))
from florence import Florence


class Seen:
    """Pictures waiting to be looked at. Florence-2 looks only when a question has no answer in the
    memory.
    """

    def __init__(self, florence, pictures, shape, batch, keys=None, looks=None):
        self.f, self.pictures, self.shape, self.batch = florence, pictures, shape, batch
        # what was seen, and which row belongs to which picture
        self.looks = {'saw': None, 'row': {}} if looks is None else looks
        self.keys = (
            keys
            or [
                hashlib.blake2b(
                    p.tobytes() + repr((p.mode, p.size, shape)).encode(), digest_size=16
                ).digest()
                for p in pictures
            ]
        )

    def __len__(self):
        return len(self.pictures)

    def __getitem__(self, some):
        return Seen(
            self.f,
            [self.pictures[i] for i in some],
            self.shape,
            self.batch,
            [self.keys[i] for i in some],
            self.looks,
        )

    def look(self, some):
        """What Florence-2 saw in these pictures. The same picture is only looked at once."""
        import torch
        row, new = (
            self.looks['row'],
            {self.keys[i]: i for i in reversed(some) if self.keys[i] not in self.looks['row']},
        )
        if new:
            new = sorted(new.values())
            saw = Florence.look(
                self.f.awake(), [self.pictures[i] for i in new], *self.shape, self.batch
            )
            old = self.looks['saw']
            row.update(
                {self.keys[i]: (0 if old is None else len(old)) + k for k, i in enumerate(new)}
            )
            self.looks['saw'] = saw if old is None else torch.cat([old, saw])
        rows = [row[self.keys[i]] for i in some]
        saw = self.looks['saw']
        return saw if rows == list(range(len(saw))) else saw[rows]


class Remembering(Florence):
    def __init__(self, file, may_ask=True):
        self.file, self.may_ask = Path(file), may_ask
        self.known = pickle.load(open(self.file, 'rb')) if self.file.exists() else {}
        self.new = self.old = 0
        self.started = False

    def awake(self):
        if not self.may_ask:
            raise LookupError('This needs a new look, and Florence-2 may not be used now')
        if not self.started:
            Florence.__init__(self)
            self.started = True
        return self

    def save(self):
        with open(f'{self.file}.new', 'wb') as f:
            pickle.dump(self.known, f)
        os.replace(f'{self.file}.new', self.file)

    def look(self, pictures, width=768, height=768, batch=4):
        return Seen(self, pictures, (width, height), batch)

    def _recall(self, seen, about, answer):
        """about(i) = everything else that can change the answer for picture i. answer(some) = ask
        Florence-2 about those pictures.
        """
        keys = [(k, *about(i)) for i, k in enumerate(seen.keys)]
        first = {}
        for i, k in enumerate(keys):
            if k not in self.known:
                first.setdefault(k, i)
        some = sorted(first.values())
        self.new += len(some)
        self.old += len(keys) - len(some)
        if some:
            self.known.update(zip([keys[i] for i in some], answer(some)))
        return [self.known[k] for k in keys]

    def ask(self, seen, task, words='', sizes=None, longest=64, beams=1, batch=32):
        return self._recall(
            seen,
            lambda i: ('ask', task, words, tuple(sizes[i]) if sizes else None, longest, beams),
            lambda some: Florence.ask(
                self.awake(), seen.look(some), task, words, [
                    sizes[i] for i in some
                ] if sizes else None, longest, beams, batch
            ),
        )

    def read(self, seen, by_line=False, shape=(768, 768), longest=None, batch=32):
        return self._recall(
            seen,
            lambda i: ('read', by_line, tuple(shape), longest),
            lambda some: Florence.read(
                self.awake(), seen.look(some), by_line, shape, longest, batch
            ),
        )

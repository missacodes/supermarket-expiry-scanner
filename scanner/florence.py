"""Runs Florence-2 on this Mac. Nothing is sent to the internet.

Looking at a picture is slow; asking about it is quick. So this looks once, then asks many
questions.
Florence-2 normally squashes every picture to 768 by 768. It can also look at a narrow strip, which
is quicker.
"""

import re
import numpy as np
import torch
from PIL import Image
from transformers import AutoProcessor, Florence2ForConditionalGeneration
from transformers.modeling_outputs import BaseModelOutput

# the small Florence-2, in the format the software library reads
SMALL = 'florence-community/Florence-2-base'


class Florence:
    def __init__(self, name=SMALL):
        self.dev = 'mps' if torch.backends.mps.is_available() else 'cpu'
        self.dtype = torch.float16 if self.dev == 'mps' else torch.float32
        self.proc = AutoProcessor.from_pretrained(name, local_files_only=True)
        self.tok = self.proc.tokenizer
        # 'eager' is twice as fast here
        self.model = Florence2ForConditionalGeneration.from_pretrained(
            name, dtype=self.dtype, attn_implementation='eager', local_files_only=True
        ).to(self.dev).eval()
        ip = self.proc.image_processor
        self.mean = np.float32(ip.image_mean)
        self.std = np.float32(ip.image_std)
        self.looks = 0

    @torch.inference_mode()
    def look(self, pictures, width=768, height=768, batch=4):
        """Look at pictures, all shown at the same size. Returns what the model saw, ready for
        questions.
        """
        seen = []
        self.looks += len(pictures)
        for i in range(0, len(pictures), batch):
            x = np.stack([
                (
                    np.asarray(p.convert('RGB').resize((width, height), Image.BICUBIC), np.float32)
                    / 255
                    - self.mean
                )
                / self.std
                for p in pictures[i:i + batch]
            ])
            seen.append(
                self.model.model.get_image_features(
                    torch.from_numpy(x).permute(0, 3, 1, 2).to(self.dev, self.dtype)
                ).pooler_output
            )
        # give memory back to the Mac
        if self.dev == 'mps':
            torch.mps.empty_cache()
        return torch.cat(seen) if seen else []

    def _answers(self, seen, task, words, longest, beams, batch, sure):
        q = self.proc._construct_prompts([task + words])[0]
        ids = torch.tensor(
            [self.tok.bos_token_id]
            + self.tok(q, add_special_tokens=False).input_ids
            + [self.tok.eos_token_id],
            device=self.dev,
        )
        said = self.model.get_input_embeddings()(ids)
        for i in range(0, len(seen), batch):
            s = seen[i:i + batch]
            e = torch.cat([s, said[None].expand(len(s), -1, -1).to(s.dtype)], 1)
            m = torch.ones(e.shape[:2], dtype=torch.long, device=self.dev)
            enc = self.model.model.language_model.encoder(inputs_embeds=e, attention_mask=m)
            r = self.model.generate(
                encoder_outputs=BaseModelOutput(last_hidden_state=enc[0]),
                attention_mask=m,
                max_new_tokens=longest,
                num_beams=beams,
                do_sample=False,
                return_dict_in_generate=True,
                output_scores=sure,
            )
            how = (
                torch.stack(
                    [
                        torch.softmax(sc.float(), -1).gather(1, r.sequences[:, k + 1:k + 2])[:, 0]
                        for k, sc in enumerate(r.scores)
                    ],
                    1,
                ).cpu().tolist()
                if sure
                else None
            )
            for j, row in enumerate(r.sequences.cpu().tolist()):
                yield row, how[j] if sure else None

    @torch.inference_mode()
    def ask(self, seen, task, words='', sizes=None, longest=64, beams=1, batch=32):
        """Ask one question about every picture. sizes = each picture's real (width, height), so
        boxes come back in real dots.
        """
        return [
            self.proc.post_process_generation(
                self.tok.decode(row, skip_special_tokens=False).replace('<pad>', ''),
                task=task,
                image_size=sizes[k] if sizes else (1000, 1000),
            )[task]
            for k, (row, _) in enumerate(
                self._answers(seen, task, words, longest, beams, batch, False)
            )
        ]

    @torch.inference_mode()
    def read(self, seen, by_line=False, shape=(768, 768), longest=None, batch=32):
        """Read the writing in every picture. Returns, for each picture, a list of lines: (text, how
        sure it is of each letter, where).
        Sureness goes from 0 to 1. Where = left, top, right, bottom as shares of the picture; None
        if it was read in one go.
        shape = the size the pictures were shown at. Florence-2 measures as if every picture were
        768 by 768, so a strip has to be corrected.
        """
        out = []
        for row, how in self._answers(
            seen,
            '<OCR_WITH_REGION>' if by_line else '<OCR>',
            '',
            longest or (64 if by_line else 32),
            1,
            batch,
            True,
        ):
            lines, ids, ps, locs = [], [], [], []

            def finish():
                text, sure = '', []
                for k in range(1, len(ids) + 1):  # one piece of the answer can hold several letters
                    t = self.tok.decode(ids[:k], skip_special_tokens=True)
                    sure += [ps[k - 1]] * (len(t) - len(text))
                    sure = sure[:len(t)]
                    text = t
                kx, ky = 768 / shape[0], 768 / shape[1]
                where = (
                    [
                        round(min(v, 1), 4)
                        for v in (
                            min(locs[::2]) * kx,
                            min(locs[1::2]) * ky,
                            max(locs[::2]) * kx,
                            max(locs[1::2]) * ky,
                        )
                    ]
                    if len(locs) == 8
                    else None
                )
                if text.strip():
                    lines.append((text, [round(p, 2) for p in sure], where))

            for t, p in zip(row[1:], how):
                if t in (self.tok.pad_token_id, self.tok.eos_token_id, self.tok.bos_token_id):
                    continue
                loc = re.fullmatch(r'<loc_(\d+)>', self.tok.convert_ids_to_tokens(t) or '')
                if loc:
                    locs.append((int(loc.group(1)) + .5) / 1000)
                    if len(locs) == 8:
                        finish()
                        ids, ps, locs = [], [], []
                else:
                    ids.append(t)
                    ps.append(p)
            finish()
            out.append(lines)
        return out

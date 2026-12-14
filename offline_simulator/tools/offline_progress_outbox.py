"""Docs-only merge planner; no Git or network access."""
import re


STAMP = re.compile(r"(?m)^## (\d{4}-\d{2}-\d{2} \d{2}:\d{2})（北京时间）[ \t]*$")


def entries(document):
    positions = tuple(STAMP.finditer(document))
    output = {}
    for index, m in enumerate(positions):
        until = positions[index+1].start() if index + 1 < len(positions) else len(document)
        raw = document[m.start():until].rstrip()
        key = m.group(1)
        if key in output or not document[m.end():until].strip():
            raise ValueError(f"duplicate or empty entry for {key}")
        output[key] = raw
    return output


def merge_progress(main, pending):
    """Append unseen dated entries; conflicting headings need reconciliation."""
    main=main.replace("\r\n","\n")
    pending=pending.replace("\r\n","\n")
    to_send=entries(pending)
    if pending.strip() and (not to_send or not STAMP.match(pending.lstrip())):
        raise ValueError("unexpected pending log header or format")
    existing=entries(main)
    missing=[]
    for stamp, body in to_send.items():
        if stamp in existing:
            if existing[stamp] != body:
                raise ValueError(f"same timestamp but different text: {stamp}")
        else:
            missing.append(body)
    return main if not missing else (main.rstrip()+"\n\n" if main.strip() else "")+"\n\n".join(missing)+"\n"


def remotely_confirmed(main, pending):
    """Check exact match in a *fresh remote read* before clearing an outbox."""
    current=entries(main.replace("\r\n","\n"))
    return tuple(k for k,v in entries(pending.replace("\r\n","\n")).items() if current.get(k)==v)

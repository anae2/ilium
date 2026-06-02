from __future__ import annotations

import json, logging, re, urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger('helos.encyclopedia')

VAULT = Path('C:/Ilium/Ilium Vault')
TOPICS = VAULT / '04 Topics'

DOMAINS = {
    'AI-Systems': ['ai','llm','agent','machine learning','neural','gpt','model','knowledge graph'],
    'Enochian-Magic': ['enochian','aethyr','angelical','watchtower','golden dawn'],
    'Ceremonial-Magic': ['ritual','invocation','evocation','magic','thelema','goetia'],
    'Esoteric-Studies': ['esoteric','occult','hermetic','kabbalah','tarot','alchemy'],
    'Helos-Internal': ['helos','ilium','daimon','thoth','graphiti','event bus'],
}
CROSS = {
    'Enochian-Magic': ['Ceremonial-Magic','Esoteric-Studies'],
    'Ceremonial-Magic': ['Enochian-Magic','Esoteric-Studies'],
    'Esoteric-Studies': ['Enochian-Magic','Ceremonial-Magic'],
    'AI-Systems': [],
    'Helos-Internal': ['AI-Systems'],
}


@dataclass
class UpdateResult:
    notes_created: int = 0
    notes_updated: int = 0
    mocs_updated: int = 0
    index_updated: bool = False
    errors: list = field(default_factory=list)


class EncyclopediaAutoUpdater:
    def __init__(self, vault_path=str(VAULT), graphiti_url='http://localhost:3100'):
        self.vault = Path(vault_path)
        self.graphiti_url = graphiti_url

    async def update_from_events(self, events):
        result = UpdateResult()
        for evt in events:
            if not evt.get('is_new') or evt.get('confidence', 0) < 0.6:
                continue
            subject = evt.get('subject', '')
            fact = evt.get('fact', '')
            domain = self._classify(subject + ' ' + fact)
            if domain:
                try:
                    self._write_note(domain, subject, fact)
                    result.notes_created += 1
                except Exception as e:
                    result.errors.append(str(e))
        if result.notes_created > 0:
            for d in DOMAINS:
                self._sync_moc(d)
            self._update_index()
        return result

    async def full_sync(self):
        result = UpdateResult()
        try:
            facts = await self._search_g('*', 200)
        except Exception as e:
            result.errors.append(str(e))
            return result
        seen = set()
        for f in facts:
            text = f.get('fact', '')
            domain = self._classify(text)
            if domain:
                try:
                    self._write_note(domain, text[:50], text)
                    result.notes_created += 1
                    seen.add(domain)
                except Exception as e:
                    result.errors.append(str(e))
        for d in seen:
            self._sync_moc(d)
        self._update_index()
        return result

    def _classify(self, text):
        tl = text.lower()
        scores = {d: sum(1 for k in kws if k in tl) for d, kws in DOMAINS.items()}
        scores = {d: s for d, s in scores.items() if s > 0}
        return max(scores, key=scores.get) if scores else None

    def _write_note(self, domain, subject, fact):
        slug = re.sub(r'[^a-zA-Z0-9]+', '-', subject[:40]).strip('-').lower() or 'fact'
        path = TOPICS / domain / (slug + '.md')
        if path.exists():
            existing = path.read_text(encoding='utf-8')
            if fact[:30] not in existing:
                path.write_text(existing.rstrip() + '\n- ' + fact + '\n', encoding='utf-8')
        else:
            now = datetime.now(timezone.utc).isoformat()
            title = slug.replace('-', ' ').title()
            rel = CROSS.get(domain, [])
            rl = '\n'.join('- [[MOC-' + x + ']]' for x in rel) if rel else '- (none)'
            c = '---\ntype: wiki\ndomain: ' + domain + '\ntags: [wiki]\ncreated: ' + now + '\n---\n\n'
            c += '# ' + title + '\n\n'
            c += '> Part of [[MOC-' + domain + ']]\n\n'
            c += '## Content\n\n- ' + fact + '\n\n'
            c += '## Related\n\n' + rl + '\n\n'
            c += '---\n*Auto-generated*\n'
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(c, encoding='utf-8')

    def _sync_moc(self, domain):
        moc = TOPICS / domain / ('MOC-' + domain + '.md')
        dd = TOPICS / domain
        if not dd.exists():
            return
        notes = [f for f in dd.glob('*.md') if not f.name.startswith(('MOC-', '_'))]
        if not notes and not moc.exists():
            return
        links = '\n'.join('- [[' + n.stem + ']]' for n in sorted(notes)) if notes else '- (none)'
        now = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
        if moc.exists():
            txt = moc.read_text(encoding='utf-8')
            txt = re.sub(r'Last updated:.*', 'Last updated: ' + now, txt)
            if '## Key Notes' in txt:
                s = txt.find('## Key Notes')
                e = txt.find('## ', s + 12)
                txt = txt[:s] + '## Key Notes\n\n' + links + '\n\n' + (txt[e:] if e > 0 else '')
            moc.write_text(txt, encoding='utf-8')
        else:
            rel = CROSS.get(domain, [])
            rl = '\n'.join('- [[MOC-' + x + ']]' for x in rel) if rel else '- (none)'
            c = '---\ntype: moc\ndomain: ' + domain + '\ntags: [moc]\n---\n\n'
            c += '# MOC: ' + domain.replace('-', ' ') + '\n\n'
            c += '## Key Notes\n\n' + links + '\n\n'
            c += '## Related MOCs\n\n' + rl + '\n\n'
            c += '---\n*Last updated: ' + now + '*\n'
            moc.parent.mkdir(parents=True, exist_ok=True)
            moc.write_text(c, encoding='utf-8')

    def _update_index(self):
        lp = TOPICS / '_Links-Index.md'
        an = {}
        for d in DOMAINS:
            dd = TOPICS / d
            if dd.exists():
                for n in dd.glob('*.md'):
                    if not n.name.startswith(('MOC-', '_')):
                        an[n.stem] = d
        L = ['---', 'type: index', 'updated: ' + datetime.now(timezone.utc).isoformat(), '', '# Wiki Links Index', '']
        for d in DOMAINS:
            dn = [n for n, x in sorted(an.items()) if x == d]
            if dn:
                L.append('## ' + d.replace('-', ' '))
                L.append('')
                for n in dn:
                    L.append('- [[' + n + ']]')
                L.append('')
        L.append('---')
        L.append('*Auto-maintained | ' + str(len(an)) + ' notes*')
        lp.parent.mkdir(parents=True, exist_ok=True)
        lp.write_text('\n'.join(L), encoding='utf-8')

    async def _search_g(self, query, n=20):
        url = self.graphiti_url + '/search'
        body = json.dumps({'query': query, 'entity_types': [], 'num_results': n}).encode()
        req = urllib.request.Request(url, data=body, method='POST')
        req.add_header('Content-Type', 'application/json')
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode())
            return data.get('results', [])


_updater = None

def get_encyclopedia_updater():
    global _updater
    if _updater is None:
        _updater = EncyclopediaAutoUpdater()
    return _updater

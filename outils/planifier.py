#!/usr/bin/env python3
"""Génère menu.json pour un cycle de 14 jours.
Usage : planifier.py AAAA-MM-JJ [--graine N] [--eviter id,id] [--imposer AAAA-MM-JJ|soir=id ...]
"""
import json, random, sys, os, datetime as dt, math
ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.dirname(ICI)
R = json.load(open(os.path.join(RACINE, 'data/recettes.json'), encoding='utf-8'))
F = json.load(open(os.path.join(RACINE, 'data/foyer.json'), encoding='utf-8'))
BY = {r['id']: r for r in R}
JOURS = ['lundi','mardi','mercredi','jeudi','vendredi','samedi','dimanche']
RAY = {'L':'Fruits et légumes','V':'Boucherie et volaille','P':'Poissonnerie','C':'Crèmerie et fromages','E':'Épicerie','S':'Surgelés','B':'Boulangerie','X':'Placard (à vérifier)'}
FRAGILE = ['salade','mâche','frisée','basilic','persil','coriandre','aneth','avocat','champignons','poisson','saumon','pavés','gnocchi','mozzarella','tomates cerises','baguette','pains','naans','pain de mie','ciboule']
ENTIER = ['', 'boîte','boîtes','bouquet','tête','branches','gousses','tranches','pot','morceau','pincée']

def args():
    a = sys.argv[1:]; o = {'debut': a[0], 'soupes': [], 'prec': [], 'graine': None, 'eviter': [], 'imposer': {}}
    i = 1
    while i < len(a):
        if a[i] == '--graine': o['graine'] = int(a[i+1]); i += 2
        elif a[i] == '--soupes': o['soupes'] = a[i+1].split(','); i += 2
        elif a[i] == '--prec': o['prec'] = a[i+1].split(','); i += 2
        elif a[i] == '--eviter': o['eviter'] = a[i+1].split(','); i += 2
        elif a[i] == '--imposer': k, v = a[i+1].split('='); o['imposer'][k] = v; i += 2
        else: i += 1
    return o

def principal(r):
    g = [x for x in r['g'] if x != 'pates']; return g[0] if g else 'pates'

def nourrit_midi(d):  # dîner de J sert au déjeuner de J+2 si c'est un jour de semaine
    return (d + dt.timedelta(days=2)).weekday() < 5

def num(q):
    try: return float(str(q).replace(',', '.'))
    except ValueError: return None

def arrondi(v, u):
    if u in ENTIER: return max(1, math.ceil(v - 0.01))
    if v >= 10: return int(round(v / 5) * 5)
    x = round(v * 4) / 4; return int(x) if x == int(x) else x

def fmt(v): return str(v).replace('.', ',')

def main():
    o = args(); rnd = random.Random(o['graine'])
    d0 = dt.date.fromisoformat(o['debut']); jours = [d0 + dt.timedelta(days=i) for i in range(14)]
    exc = F.get('exceptions', {})
    def ex(d, m): return exc.get(d.isoformat() + '|' + m)
    plats = [r for r in R if r['type'] == 'plat']
    # --- dîners
    soirs = []; pris = set(); pates = 0
    for i, d in enumerate(jours):
        if ex(d, 'soir'): soirs.append(None); continue
        imp = o['imposer'].get(d.isoformat() + '|soir')
        if imp: soirs.append(imp); pris.add(imp); continue
        besoin = nourrit_midi(d); prev = BY[soirs[-1]] if soirs and soirs[-1] else None
        pool = [r for r in plats if not r['w'] and r['id'] not in pris]
        rnd.shuffle(pool); pool.sort(key=lambda r: r['id'] in o['eviter'])
        choix = None
        for r in pool:
            if besoin and not r['r']: continue
            if i == 0 and r['t'] > 10: continue
            if prev and principal(prev) == principal(r): continue
            if 'pates' in r['g'] and (pates >= F['max_pates_par_cycle'] or (prev and 'pates' in prev['g'])): continue
            choix = r; break
        choix = choix or next(r for r in pool if r['r'] or not besoin)
        pris.add(choix['id']); pates += 'pates' in choix['g']; soirs.append(choix['id'])
    # --- midis du week-end
    we = [r for r in plats if r['w']]; rnd.shuffle(we); we.sort(key=lambda r: r['id'] in o['eviter'])
    midis_we = {}; k = 0
    for d in jours:
        if d.weekday() >= 5 and not ex(d, 'midi'):
            imp = o['imposer'].get(d.isoformat() + '|midi')
            if imp: midis_we[d] = imp; continue
            s_id = soirs[(d - d0).days]; tag = principal(BY[s_id]) if s_id else None
            cand = [r for r in we if r['id'] not in midis_we.values() and principal(r) != tag] or we
            midis_we[d] = cand[0]['id']
    # --- soupes (cycle qui commence le jour du retrait Drive, un lundi)
    # (jour de cuisson, jours servis, jours servis depuis le congélateur, parts cuisinées)
    plan_soupes = [(0, [0, 1, 2, 3, 4], [3, 4], 10), (5, [5, 6, 7, 8], [], 8), (6, [9, 10, 11], [9, 10, 11], 6), (12, [12, 13], [], 8)]
    soupes = [r['id'] for r in R if r['type'] == 'soupe']; rnd.shuffle(soupes)
    if o['soupes']: soupes = ['s-' + x if not x.startswith('s-') else x for x in o['soupes']]
    soupe_de = {}; cuisson_soupe = {}; decongeler = {}
    for n, (c, servis, congel, nb) in enumerate(plan_soupes):
        sp = soupes[n % len(soupes)]
        cuisson_soupe[jours[c]] = (sp, servis, congel, nb)
        for j in servis: soupe_de[jours[j]] = sp
        for j in congel:
            if not ex(jours[j], 'soir'): decongeler[jours[j - 1]] = sp
    # --- desserts en rotation
    ds = F['desserts']; kd = 0; compte = {x['nom']: 0 for x in ds}
    def dessert(n):
        nonlocal kd
        x = ds[kd % len(ds)]; kd += 1; compte[x['nom']] += n; return x['nom']
    # --- construction des jours
    sortie = []; parts = {}; soupe_parts = {}
    for i, d in enumerate(jours):
        sid = soirs[i]
        p = None
        if sid:
            p = F['personnes_soir'] + (1 if nourrit_midi(d) and BY[sid]['r'] and not (i + 2 < 14 and ex(jours[i + 2], 'midi')) else 0)
            parts[sid] = parts.get(sid, 0) + p
        # midi
        if ex(d, 'midi'): midi = {'type': 'fete', 'note': ex(d, 'midi')}
        elif d.weekday() >= 5:
            mid = midis_we[d]; parts[mid] = parts.get(mid, 0) + F['personnes_midi_weekend']
            midi = {'type': 'recette', 'id': mid, 'personnes': F['personnes_midi_weekend']}
        else:
            src = i - 2; s = soirs[src] if src >= 0 else (o['prec'][src + 2] if len(o['prec']) == 2 and o['prec'][src + 2] in BY else None)
            if s and BY[s]['r']: midi = {'type': 'reste', 'id': s, 'de': (d - dt.timedelta(days=2)).isoformat(), 'personnes': 1}
            else: midi = {'type': 'libre', 'note': 'Une boîte du congélateur ou les restes du frigo', 'personnes': 1}
        if midi['type'] != 'fete': midi['dessert'] = dessert(midi.get('personnes', 1))
        soir = {'type': 'fete', 'note': ex(d, 'soir')} if not sid else {'type': 'recette', 'id': sid, 'parts': p, 'dessert': dessert(2)}
        rap = []
        if sid and soupe_de.get(d):
            sp = soupe_de[d]; soir['soupe'] = sp
            soupe_parts[sp] = soupe_parts.get(sp, 0) + 2
        if sid and p and p > 2:
            rap.append('Cuisinez %d parts : gardez-en une pour le déjeuner de %s.' % (p, JOURS[(d + dt.timedelta(days=2)).weekday()]))
        if d in cuisson_soupe:
            sp, servis, congel, nb = cuisson_soupe[d]
            txt = 'Préparez la soupe : %s, %d parts (Cookeo, 15 min de travail).' % (BY[sp]['n'], nb)
            if congel and len(congel) == len(servis): txt += ' Mettez-la au congélateur en boîtes de 2 parts : elle sert de mercredi à vendredi prochain.'
            elif congel: txt += ' Congelez tout de suite %d boîtes de 2 parts pour jeudi et vendredi.' % len(congel)
            if nb > 2 * len(servis) and not congel: txt += ' Congelez les %d parts en trop : réserve pour un midi.' % (nb - 2 * len(servis))
            rap.append(txt)
        if d in decongeler:
            rap.append('Ce soir, passez une boîte de soupe (2 parts) du congélateur au frigo pour demain.')
        if midi['type'] == 'recette':
            rap.insert(0, 'Midi : on cuisine, prévoyez %d min.' % BY[midi['id']]['tt'])
        sortie.append({'date': d.isoformat(), 'midi': midi, 'soir': soir, 'rappels': rap})
    # --- courses
    lignes = {}
    def ajoute(rid, p, sem):
        r = BY[rid]; f = p / r['b']
        for s in r['i']:
            q, u, n, ray = s.split('|'); k = (n, u)
            e = lignes.setdefault(k, {'nom': n, 'unite': u, 'rayon': ray, 'q': 0.0, 'num': True, 'semaines': set()})
            v = num(q)
            if v is None: e['num'] = False
            else: e['q'] += v * f
            e['semaines'].add(sem)
    for i, j in enumerate(sortie):
        sem = 1 if i < 7 else 2
        if j['soir']['type'] == 'recette': ajoute(j['soir']['id'], j['soir']['parts'], sem)
        if j['midi']['type'] == 'recette': ajoute(j['midi']['id'], j['midi']['personnes'], sem)
    for d, (sp, servis, congel, nb) in cuisson_soupe.items():
        ajoute(sp, nb, 1 if (d - d0).days < 7 else 2)
    drive = {}; complement = {}
    for e in lignes.values():
        frag = e['rayon'] == 'P' or any(w in e['nom'].lower() for w in FRAGILE)
        it = {'nom': e['nom'], 'quantite': (fmt(arrondi(e['q'], e['unite'])) + (' ' + e['unite'] if e['unite'] else '')) if e['num'] else ''}
        cible = complement if (frag and e['semaines'] == {2}) else drive
        cible.setdefault(e['rayon'], []).append(it)
    for x in ds:
        if compte[x['nom']]: drive.setdefault(x['rayon'], []).append({'nom': x['nom'] + ' (desserts)', 'quantite': '%d %s' % (compte[x['nom']], x['unite'])})
    def liste(m): return [{'rayon': RAY[k], 'code': k, 'articles': sorted(m[k], key=lambda a: a['nom'].lower())} for k in RAY if k in m]
    used = set()
    for j in sortie:
        for m in (j['midi'], j['soir']):
            if m.get('id'): used.add(m['id'])
            if m.get('soupe'): used.add(m['soupe'])
    out = {'genere': dt.datetime.now().isoformat(timespec='minutes'), 'debut': jours[0].isoformat(), 'fin': jours[-1].isoformat(),
           'jours': sortie, 'recettes': {k: BY[k] for k in sorted(used)},
           'courses': {'drive': liste(drive), 'complement': liste(complement), 'complement_quand': (d0 + dt.timedelta(days=9)).isoformat()}}
    json.dump(out, open(os.path.join(RACINE, 'menu.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for j in sortie:
        print(j['date'], j['midi'].get('id') or j['midi'].get('note'), '|', j['soir'].get('id') or j['soir'].get('note'), j['soir'].get('parts', ''), j['soir'].get('soupe', ''))

if __name__ == '__main__': main()

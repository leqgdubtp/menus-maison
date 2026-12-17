#!/usr/bin/env python3
"""Génère menu.json pour un cycle de 14 jours.
Usage : planifier.py AAAA-MM-JJ [--graine N] [--prec sam,dim] [--reserve id,id,id] [--eviter id,id] [--imposer AAAA-MM-JJ|soir=id ...]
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
    a = sys.argv[1:]; o = {'debut': a[0], 'soupes': [], 'prec': [], 'graine': None, 'eviter': [], 'imposer': {}, 'reserve': []}
    i = 1
    while i < len(a):
        if a[i] == '--graine': o['graine'] = int(a[i+1]); i += 2
        elif a[i] == '--soupes': o['soupes'] = a[i+1].split(','); i += 2
        elif a[i] == '--prec': o['prec'] = a[i+1].split(','); i += 2
        elif a[i] == '--reserve': o['reserve'] = a[i+1].split(','); i += 2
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
    # --- fournées du soir : le Cookeo tourne pour 4 ou 6 parts
    # (jour de cuisson, parts, soirs servis à 2, déjeuners servis à 1) ; le reste part au congélateur
    reserve_in = o['reserve']
    fournees = []
    for w in (0, 1):
        b = 7 * w
        fournees += [(b, 6, [b, b + 3], [b + 2]), (b + 1, 6, [b + 1, b + 4], [b + 3])]
        if w == 0 and len(reserve_in) < 3: fournees.append((b + 2, 4, [b + 2], [b + 4]))
        fournees += [(b + 5, 4, [b + 5], [b + 7]), (b + 6, 4, [b + 6], [b + 8])]
    fournees.sort()
    soirs = [None] * 14; plat_de = {}; pates = 0; pris = set()
    for c, nb, servis, midis in fournees:
        if o['imposer'].get(jours[c].isoformat() + '|soir'):
            choix = BY[o['imposer'][jours[c].isoformat() + '|soir']]
        else:
            pool = [r for r in plats if not r['w'] and r['r'] and r['id'] not in pris]
            rnd.shuffle(pool); pool.sort(key=lambda r: r['id'] in o['eviter'])
            def ok(r):
                if c == 0 and r['t'] > 10: return False
                for j in servis:
                    for v in (j - 1, j + 1):
                        if 0 <= v < 14 and soirs[v]:
                            p = BY[soirs[v]]
                            if principal(p) == principal(r) or ('pates' in p['g'] and 'pates' in r['g']): return False
                if 'pates' in r['g'] and pates >= F['max_pates_par_cycle']: return False
                return True
            choix = next((r for r in pool if ok(r)), pool[0])
        pris.add(choix['id']); pates += 'pates' in choix['g']; plat_de[c] = choix['id']
        for j in servis: soirs[j] = choix['id']
    # réserve du congélateur : mercredi soir (2 parts) et vendredi midi (1 part) quand on ne cuisine pas le mercredi
    reserve_soir = {}; reserve_midi = {}
    if len(reserve_in) >= 3: reserve_soir[2] = reserve_in[:2]; reserve_midi[4] = [reserve_in[2]]
    reserve_soir[9] = [plat_de[0], plat_de[1]]
    reserve_midi[11] = [plat_de[2] if 2 in plat_de else plat_de[5]]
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
    sortie = []
    four = {c: (nb, servis, midis) for c, nb, servis, midis in fournees}
    cuit_le = {}
    for c, nb, servis, midis in fournees:
        for j in servis[1:]: cuit_le[j] = c
    def jn(i): return JOURS[(d0 + dt.timedelta(days=i)).weekday()]
    def noms(ids): return ' et '.join(BY[x]['n'] for x in ids)
    for i, d in enumerate(jours):
        rap = []
        # midi
        if ex(d, 'midi'): midi = {'type': 'fete', 'note': ex(d, 'midi')}
        elif d.weekday() >= 5:
            mid = midis_we[d]
            midi = {'type': 'recette', 'id': mid, 'personnes': F['personnes_midi_weekend']}
        elif i in reserve_midi:
            midi = {'type': 'reserve', 'ids': reserve_midi[i], 'personnes': 1}
        else:
            src = i - 2
            s = soirs[src] if src >= 0 else (o['prec'][src + 2] if len(o['prec']) == 2 and o['prec'][src + 2] in BY else None)
            if s and BY[s]['r']: midi = {'type': 'reste', 'id': s, 'de': (d - dt.timedelta(days=2)).isoformat(), 'personnes': 1}
            else: midi = {'type': 'libre', 'note': 'Restes du frigo ou une part de la réserve du congélateur', 'personnes': 1}
        if midi['type'] != 'fete': midi['dessert'] = dessert(midi.get('personnes', 1))
        # soir
        if ex(d, 'soir'): soir = {'type': 'fete', 'note': ex(d, 'soir')}
        elif i in four:
            nb, servis, midis = four[i]; sid = soirs[i]
            soir = {'type': 'recette', 'id': sid, 'parts': nb}
            det = ['2 pour ce soir']
            for j in servis[1:]: det.append('2 pour %s soir (au frigo)' % jn(j))
            for j in midis: det.append('1 pour votre déjeuner de %s' % jn(j))
            reste = nb - 2 * len(servis) - len(midis)
            if reste > 0: det.append('%d au congélateur (réserve)' % reste)
            rap.append('Cuisinez %d parts : %s.' % (nb, ', '.join(det)))
        elif i in cuit_le:
            soir = {'type': 'rechauffe', 'id': soirs[i], 'de': jours[cuit_le[i]].isoformat()}
        elif i in reserve_soir:
            soir = {'type': 'reserve', 'ids': reserve_soir[i]}
        else:
            soir = {'type': 'fete', 'note': 'Soir libre'}
        if soir['type'] != 'fete':
            soir['dessert'] = dessert(2)
            if soupe_de.get(d): soir['soupe'] = soupe_de[d]
        sortie.append({'date': d.isoformat(), 'midi': midi, 'soir': soir, 'rappels': rap})
    # rappels de décongélation (la veille au soir)
    for i in range(1, 14):
        sortir = []
        if i in reserve_soir: sortir.append(' et '.join('1 part de ' + BY[x]['n'] for x in reserve_soir[i]) + ' pour le dîner de demain')
        if sortir: sortie[i - 1]['rappels'].append('Ce soir, sortez du congélateur ' + ' ; '.join(sortir) + '.')
    for i in reserve_midi:
        if i >= 1: sortie[i - 1]['rappels'].append('Ce soir, sortez du congélateur 1 part de %s pour votre déjeuner de demain.' % noms(reserve_midi[i]))
    for i, d in enumerate(jours):
        rap = sortie[i]['rappels']; midi = sortie[i]['midi']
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
    # --- courses
    lignes = {}
    def ajoute(rid, p, sem):
        r = BY[rid]; f = p / r['b']
        for s in r['i']:
            q, u, n, ray = s.split('|'); v0 = num(q)
            if u == 'kg' and v0 is not None: q, u = str(v0 * 1000), 'g'
            if u == 'cl' and v0 is not None: q, u = str(v0 * 10), 'ml'
            k = (' '.join(w[:-1] if len(w) > 3 and w.endswith('s') and not w.endswith('ss') else w for w in n.lower().split()), u)
            if k in lignes and len(n) > len(lignes[k]['nom']): lignes[k]['nom'] = n
            e = lignes.setdefault(k, {'nom': n, 'unite': u, 'rayon': ray, 'q': 0.0, 'num': True, 'semaines': set()})
            v = num(q)
            if v is None: e['num'] = False
            else: e['q'] += v * f
            e['semaines'].add(sem)
    for i, j in enumerate(sortie):
        sem = 1 if i < 7 else 2
        if j['soir']['type'] == 'recette' and j['soir'].get('parts'): ajoute(j['soir']['id'], j['soir']['parts'], sem)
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
            for x in m.get('ids', []): used.add(x)
            if m.get('soupe'): used.add(m['soupe'])
    out = {'genere': dt.datetime.now().isoformat(timespec='minutes'), 'debut': jours[0].isoformat(), 'fin': jours[-1].isoformat(),
           'jours': sortie, 'recettes': {k: BY[k] for k in sorted(used)},
           'courses': {'drive': liste(drive), 'complement': liste(complement), 'complement_quand': (d0 + dt.timedelta(days=9)).isoformat()},
           'suite': {'prec': [soirs[12], soirs[13]], 'reserve': [plat_de[7], plat_de[8], plat_de[12]]}}
    json.dump(out, open(os.path.join(RACINE, 'menu.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for j in sortie:
        print(j['date'], j['midi']['type'], j['midi'].get('id') or j['midi'].get('ids') or j['midi'].get('note'), '|', j['soir']['type'], j['soir'].get('id') or j['soir'].get('ids') or j['soir'].get('note'), j['soir'].get('parts', ''), j['soir'].get('soupe', ''))

if __name__ == '__main__': main()

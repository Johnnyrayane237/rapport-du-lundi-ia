"""Étape 4 : le rapport, une page HTML autonome (lisible dans un navigateur ou un e-mail)."""

from __future__ import annotations

from html import escape

from .commentaire import MOIS, annoter, euros, pct

STYLE = """
:root{--nuit:#0B1730;--bleu:#1557D6;--or:#C9A24D;--encre:#14213D;--gris:#5E687C;--trait:#E3E8F0;--fond:#F5F7FB}
*{box-sizing:border-box}body{margin:0;background:var(--fond);font:15px/1.5 "Segoe UI",system-ui,-apple-system,sans-serif;color:var(--encre)}
.page{max-width:980px;margin:0 auto;padding:28px 20px 40px}
header{background:var(--nuit);color:#fff;border-radius:14px;padding:22px 26px;display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;align-items:flex-end}
header small{display:block;font:600 11px/1.4 ui-monospace,Consolas,monospace;letter-spacing:.14em;text-transform:uppercase;color:var(--or)}
header h1{margin:4px 0 0;font-size:26px;letter-spacing:-.01em}header .p{color:#B9C6E0;font-size:14px}
.demo{font:600 10px ui-monospace,Consolas,monospace;letter-spacing:.12em;text-transform:uppercase;color:#D2B26A;border:1px solid #57491F;border-radius:20px;padding:4px 10px}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:16px 0}
.kpi{background:#fff;border:1px solid var(--trait);border-radius:12px;padding:14px 16px}
.kpi .l{font-size:12px;color:var(--gris)}.kpi .v{font-size:26px;font-weight:700;letter-spacing:-.02em;margin:2px 0}
.kpi .d{font-size:12.5px;font-weight:600}.up{color:#1F7A3E}.down{color:#B4372E}.flat{color:var(--gris)}
.bloc{background:#fff;border:1px solid var(--trait);border-radius:12px;padding:16px 18px;margin-bottom:14px}
.bloc h2{font-size:15px;margin:0 0 10px}.bloc h2 span{font-weight:400;color:var(--gris);font-size:13px}
.grille{display:grid;grid-template-columns:1.25fr 1fr;gap:14px}
.ia{border-left:4px solid var(--or)}.ia p{margin:0 0 6px}
.badge{display:inline-block;font-size:11.5px;font-weight:600;border-radius:20px;padding:3px 10px;margin-bottom:10px}
.badge.ok{background:#E6F6EA;color:#1F6A34}.badge.regles{background:#EEF0F4;color:#4A5468}
table{width:100%;border-collapse:collapse;font-size:13.5px}th{text-align:left;font-size:11.5px;color:var(--gris);font-weight:600;padding:6px 8px;border-bottom:1px solid var(--trait)}
td{padding:7px 8px;border-bottom:1px solid #F0F3F8}td.n{text-align:right;font-variant-numeric:tabular-nums}
.barre{height:8px;border-radius:4px;background:var(--bleu)}
.etat{font-size:11.5px;font-weight:600;border-radius:20px;padding:2px 9px;white-space:nowrap}
.etat.r{background:#FCE9E7;color:#9A2F28}.etat.o{background:#FBF1DA;color:#7A5C1B}.etat.v{background:#E6F6EA;color:#1F6A34}
/* L'erreur évitée */
.evite{background:#fff;border:1px solid var(--trait);border-radius:14px;padding:18px 20px;margin-bottom:14px}
.evite h2{font-size:15px;margin:0 0 2px}.evite .sous{color:var(--gris);font-size:13px;margin:0 0 14px}
.duo{display:grid;grid-template-columns:1fr 56px 1fr;align-items:stretch;gap:0}
.cas{border-radius:12px;padding:14px 16px}
.cas.brut{background:#FDF1EF;border:1px solid #F3CFC9}.cas.net{background:#ECF7EF;border:1px solid #C5E6CF}
.cas .t{font:600 10.5px ui-monospace,Consolas,monospace;letter-spacing:.12em;text-transform:uppercase}
.cas.brut .t{color:#9A2F28}.cas.net .t{color:#1F6A34}
.cas .m{font-size:30px;font-weight:750;letter-spacing:-.02em;margin:4px 0 0}
.cas.brut .m{color:#9A2F28;text-decoration:line-through;text-decoration-thickness:2px;text-decoration-color:#D9786D}
.cas.net .m{color:#14532D}
.cas .v{font-size:13.5px;font-weight:650}.cas.brut .v{color:#B4372E}.cas.net .v{color:#1F6A34}
.cas .x{font-size:12px;color:var(--gris);margin-top:6px}
.fleche{display:flex;align-items:center;justify-content:center;color:var(--gris);font-size:22px}
.compo{margin-top:16px}.compo .barre-comp{display:flex;height:14px;border-radius:7px;overflow:hidden;background:#EEF1F6;gap:2px}
.compo .ok{background:var(--bleu)}.compo .err{background:repeating-linear-gradient(135deg,#D9534A 0 6px,#E98A82 6px 12px)}
.compo .leg{display:flex;justify-content:space-between;font-size:12px;color:var(--gris);margin-top:6px;gap:12px;flex-wrap:wrap}
.causes{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
.cause{font-size:12.5px;border:1px solid var(--trait);border-radius:20px;padding:4px 11px;background:#FAFBFD}
.cause b{font-variant-numeric:tabular-nums}
/* Les nombres vérifiés du commentaire */
.nb{position:relative;border-radius:4px;padding:0 3px;font-variant-numeric:tabular-nums;white-space:nowrap;cursor:help}
.nb[data-src]:hover::after{content:attr(data-src);position:absolute;left:-4px;bottom:calc(100% + 8px);z-index:5;width:max-content;max-width:280px;white-space:normal;background:var(--nuit);color:#fff;font-size:12px;font-weight:500;line-height:1.4;padding:7px 10px;border-radius:8px;box-shadow:0 8px 24px rgba(11,23,48,.25);text-decoration:none}
.nb[data-src]:hover::before{content:'';position:absolute;left:10px;bottom:calc(100% - 2px);border:5px solid transparent;border-top-color:var(--nuit);z-index:5}
.cats{margin-top:14px;border-top:1px solid #F0F3F8;padding-top:12px}.cats h3{font-size:13px;margin:0 0 8px}
.cat{display:grid;grid-template-columns:110px 1fr 74px;align-items:center;gap:10px;font-size:13px;margin:5px 0}
.cat .b{height:8px;border-radius:4px;background:#7FA6EC}.cat .n{text-align:right;font-variant-numeric:tabular-nums}
.nb.ok{background:#E3F4E8;color:#14532D;box-shadow:inset 0 -2px 0 #7CC495}
.nb.ko{background:#FCE3E0;color:#9A2F28;text-decoration:line-through;box-shadow:inset 0 -2px 0 #E58A80}
.verif{margin-top:10px;padding-top:10px;border-top:1px dashed var(--trait);font-size:12.5px;color:var(--gris)}
.verif strong{color:#1F6A34}.verif .aide{display:block;margin-top:2px;font-size:11.5px}
.rejet{margin-top:8px;font-size:12.5px;background:#FBF6F5;border-radius:8px;padding:8px 10px;color:#5A3A36}
.rejet .t{font-weight:650;color:#9A2F28}
@media(max-width:760px){.duo{grid-template-columns:1fr}.fleche{transform:rotate(90deg);height:36px}}
footer{color:var(--gris);font-size:12px;margin-top:18px;text-align:center}
@media(max-width:760px){.kpis{grid-template-columns:repeat(2,1fr)}.grille{grid-template-columns:1fr}}
"""


def _sens(v):
    return "flat" if v in (None, 0) else ("up" if v > 0 else "down")


def courbe(historique: list[dict], largeur=520, hauteur=250) -> str:
    """Courbe SVG du chiffre d'affaires par semaine ; la dernière semaine est en or."""
    vals = [h["ca"] for h in historique]
    bas, haut = min(vals) * 0.95, max(vals) * 1.03
    g, d, t, b = 44, 12, 14, 26
    def x(i): return g + i * (largeur - g - d) / max(1, len(vals) - 1)
    def y(v): return t + (haut - v) / (haut - bas) * (hauteur - t - b)
    s = [f'<svg viewBox="0 0 {largeur} {hauteur}" width="100%" role="img" aria-label="Chiffre d\'affaires par semaine">']
    for k in range(3):
        v = bas + (haut - bas) * k / 2
        s.append(f'<line x1="{g}" x2="{largeur - d}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#EEF1F6"/>'
                 f'<text x="{g - 6}" y="{y(v) + 4:.1f}" text-anchor="end" font-size="10" fill="#8B95A8">{v / 1000:.0f}k</text>')
    pts = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(vals))
    s.append(f'<polyline points="{pts}" fill="none" stroke="#1557D6" stroke-width="2.2" stroke-linejoin="round"/>')
    for i, h in enumerate(historique):
        dernier = i == len(vals) - 1
        s.append(f'<circle cx="{x(i):.1f}" cy="{y(h["ca"]):.1f}" r="{5 if dernier else 3.5}" fill="{"#C9A24D" if dernier else "#1557D6"}" stroke="#fff" stroke-width="2"><title>Semaine {h["numero"]} : {euros(h["ca"])}</title></circle>'
                 f'<text x="{x(i):.1f}" y="{hauteur - 8}" text-anchor="middle" font-size="10.5" fill="#8B95A8">S{h["numero"]}</text>')
    return "".join(s) + "</svg>"


def _signe(x: float) -> str:
    return ("+" if x > 0 else "−") + euros(abs(x))


def bloc_erreur_evitee(ind: dict) -> str:
    """Le fichier brut, tel qu'il aurait été additionné sans contrôle, face au chiffre contrôlé."""
    imp = ind.get("impact")
    if not imp or not imp["ecart"]:
        return ""
    s, v = ind["semaine"], ind["variations"]
    part_ok = s["ca"] / imp["ca_brut"] * 100 if imp["ca_brut"] > 0 else 100
    causes = "".join(f'<span class="cause">{escape(c["type"])} · {c["lignes"]} ligne{"s" if c["lignes"] > 1 else ""} : '
                     f'<b>{_signe(c["montant"])}</b></span>' for c in imp["causes"])
    return f"""<section class="evite"><h2>L'erreur évitée cette semaine</h2>
<p class="sous">Sans les contrôles, le rapport aurait annoncé <b>{pct(imp['variation_brute'])}</b> au lieu de <b>{pct(v['ca'])}</b>.</p>
<div class="duo">
  <div class="cas brut"><div class="t">Fichier brut, additionné tel quel</div><div class="m">{euros(imp['ca_brut'])}</div>
    <div class="v">{pct(imp['variation_brute'])} vs semaine précédente</div><div class="x">Les lignes en erreur sont additionnées avec les autres.</div></div>
  <div class="fleche" aria-hidden="true">→</div>
  <div class="cas net"><div class="t">Après les 6 contrôles</div><div class="m">{euros(s['ca'])}</div>
    <div class="v">{pct(v['ca'])} vs semaine précédente</div><div class="x">Le chiffre publié. Chaque ligne écartée est listée plus bas.</div></div>
</div>
<div class="compo"><div class="barre-comp" role="img" aria-label="Part du fichier brut écartée par les contrôles">
  <div class="ok" style="width:{part_ok:.1f}%"></div><div class="err" style="width:{100 - part_ok:.1f}%"></div></div>
  <div class="leg"><span>■ Ventes contrôlées : {euros(s['ca'])}</span><span>Écarté : {_signe(imp['ecart'])} ({pct(imp['ecart_pct']).lstrip('+')} du chiffre réel)</span></div></div>
<div class="causes">{causes}</div></section>"""


def commentaire_verifie(com: dict, faits: dict | None) -> str:
    """Le commentaire, chaque nombre surligné : vert s'il vient des calculs, rouge barré sinon."""
    def rendu(texte):
        if faits is None:
            return escape(texte, quote=False)
        html = []
        for morceau, origines in annoter(texte, faits):
            if origines is None:
                html.append(escape(morceau, quote=False))
            elif origines:
                titre = "Retrouvé dans les calculs : " + " / ".join(dict.fromkeys(origines))
                html.append(f'<span class="nb ok" data-src="{escape(titre)}">{escape(morceau)}</span>')
            else:
                html.append(f'<span class="nb ko" data-src="Absent des calculs : nombre inventé, texte rejeté">{escape(morceau)}</span>')
        return "".join(html)

    paragraphes = "".join(f"<p>{rendu(l)}</p>" for l in com["texte"].splitlines() if l.strip())
    if faits is None:
        return paragraphes
    from .commentaire import nombres, verifier
    total, inventes = len(nombres(com["texte"])), len(verifier(com["texte"], faits))
    verif = (f'<div class="verif"><strong>✓ {total} nombres cités, {total - inventes} retrouvés dans les calculs, '
             f'{inventes} inventé{"s" if inventes > 1 else ""}.</strong>'
             f'<span class="aide">Survolez un nombre pour voir d\'où il vient.</span>')
    for r in com.get("rejets", []):
        verif += (f'<div class="rejet"><span class="t">Essai {r["essai"]} de l\'IA, rejeté par le script :</span> '
                  f'{rendu(r["texte"].splitlines()[0] if r["texte"] else "")}…</div>')
    return paragraphes + verif + "</div>"


def generer(ind: dict, anomalies, com: dict, config: dict, faits: dict | None = None) -> str:
    s, v, l, d = ind["semaine"], ind["variations"], ind["lundi"], ind["dimanche"]
    periode = f"du {l.day} au {d.day} {MOIS[d.month - 1]} {d.year}"
    kpis = [("Chiffre d'affaires HT", euros(s["ca"]), v["ca"]), ("Commandes", f"{s['commandes']}", v["commandes"]),
            ("Panier moyen HT", euros(s["panier"]), v["panier"]),
            ("Anomalies trouvées", f"{len(anomalies)}", None)]
    html_kpis = "".join(
        f'<div class="kpi"><div class="l">{escape(lb)}</div><div class="v">{escape(val)}</div>'
        f'<div class="d {_sens(var)}">{"vs semaine précédente : " + pct(var) if var is not None else "avant tout calcul"}</div></div>'
        for lb, val, var in kpis)

    max_ca = max(r["ca"] for r in ind["regions"]) or 1
    seuil = config["seuils"]["variation_notable_pct"]
    lignes_regions = "".join(
        f'<tr><td>{escape(r["region"])}</td><td class="n">{euros(r["ca"])}</td>'
        f'<td style="width:34%"><div class="barre" style="width:{r["ca"] / max_ca * 100:.0f}%"></div></td>'
        f'<td class="n {_sens(r["variation"])}">{pct(r["variation"])}{" ⚑" if r["variation"] is not None and abs(r["variation"]) >= seuil else ""}</td></tr>'
        for r in ind["regions"])

    def etat(action):
        return "r" if action.startswith(("Exclue", "Retirée")) else ("o" if "compléter" in action else "v")
    lignes_anomalies = "".join(
        f'<tr><td>{escape(a.type)}</td><td>{escape(str(a.id_commande))}</td><td>{escape(str(a.detail))}</td>'
        f'<td><span class="etat {etat(a.action)}">{escape(a.action)}</span></td></tr>'
        for a in anomalies.itertuples()) or '<tr><td colspan="4">Aucune anomalie cette semaine.</td></tr>'

    if com["source"] == "ia":
        badge = f'<span class="badge ok">✓ Rédigé par l\'IA · {com["chiffres_verifies"]} chiffres recontrôlés par le script</span>'
    else:
        badge = f'<span class="badge regles">Commentaire écrit par les règles · {com["chiffres_verifies"]} chiffres issus du calcul</span>'
    commentaire = commentaire_verifie(com, faits)
    max_cat = max((c["ca"] for c in ind["categories"]), default=0) or 1
    cats = "".join(f'<div class="cat"><span>{escape(c["categorie"])}</span><div class="b" style="width:{c["ca"] / max_cat * 100:.0f}%"></div>'
                   f'<span class="n">{euros(c["ca"])}</span></div>' for c in ind["categories"])
    cats = f'<div class="cats"><h3>Par catégorie, cette semaine</h3>{cats}</div>' if cats else ""

    return f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Rapport du lundi · semaine {ind['numero_semaine']}</title><style>{STYLE}</style></head><body><div class="page">
<header><div><small>{escape(config['entreprise'])} · rapport du lundi</small><h1>Semaine {ind['numero_semaine']}</h1><div class="p">{periode}</div></div><span class="demo">Démo · données fictives</span></header>
<div class="kpis">{html_kpis}</div>
{bloc_erreur_evitee(ind)}
<div class="grille">
  <div class="bloc"><h2>Chiffre d'affaires HT <span>· {len(ind['historique'])} dernières semaines</span></h2>{courbe(ind['historique'])}{cats}</div>
  <div class="bloc ia"><h2>Le commentaire de la semaine</h2>{badge}{commentaire}</div>
</div>
<div class="bloc"><h2>Par région <span>· ⚑ variation d'au moins {seuil} %</span></h2><table><thead><tr><th>Région</th><th style="text-align:right">CA HT</th><th></th><th style="text-align:right">Variation</th></tr></thead><tbody>{lignes_regions}</tbody></table></div>
<div class="bloc"><h2>Contrôle des données <span>· chaque anomalie, et ce qui en a été fait</span></h2><table><thead><tr><th>Type</th><th>Commande</th><th>Détail</th><th>Action</th></tr></thead><tbody>{lignes_anomalies}</tbody></table></div>
<footer>{escape(config['mention_demo'])} Rapport produit automatiquement par un script Python · projet A03.</footer>
</div></body></html>"""

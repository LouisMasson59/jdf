"""Envoie une commande web à Openbravo (External Order Loader).
Les identifiants viennent des secrets GitHub, jamais du site."""
import base64, json, os, sys, urllib.error, urllib.request

CHEMIN = ("org.openbravo.mobile.core.service.jsonrest/"
          "org.openbravo.retail.posterminal.ExternalOrderLoader")


def lire_commande(texte, touchpoints):
    cmd = json.loads(texte)
    if not cmd.get("messageId") or len(cmd.get("data", [])) != 1:
        raise ValueError("Commande incomplète : messageId et une seule commande attendus.")
    if cmd.get("posTerminal") not in touchpoints:
        raise ValueError(f"Touchpoint refusé : {cmd.get('posTerminal')}")
    return cmd


def main():
    env = os.environ
    points = [t.strip() for t in env["TOUCHPOINTS"].split(",") if t.strip()]
    cmd = lire_commande(env["COMMANDE"], points)
    url = env["OPENBRAVO_URL"].removeprefix("https://").strip("/")
    cle = base64.b64encode(f"{env['OPENBRAVO_USER']}:{env['OPENBRAVO_PASSWORD']}".encode()).decode()
    req = urllib.request.Request(
        f"https://{url}/{CHEMIN}", data=json.dumps(cmd).encode(), method="POST",
        headers={"Content-Type": "application/json", "Authorization": f"Basic {cle}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            rep = json.loads(r.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"Openbravo a répondu {e.code} : {e.read().decode(errors='replace')[:1500]}")
    statut = rep.get("response", {}).get("status")
    numero = cmd["data"][0].get("documentNo")
    if statut != 0:
        sys.exit(f"Commande {numero} refusée : {json.dumps(rep, ensure_ascii=False)[:1500]}")
    print(f"Commande {numero} créée dans Openbravo.")


if __name__ == "__main__":
    main()

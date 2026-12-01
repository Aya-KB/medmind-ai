import sys, mimetypes
from app import vision
path = sys.argv[1]
mime = mimetypes.guess_type(path)[0] or "image/jpeg"
data = open(path, "rb").read()
print("taille :", len(data), "octets |", mime)
print("modele :", getattr(vision, "MODEL", None) or getattr(vision, "VISION_MODEL", None))
try:
    print(vision.vision_json('Réponds en JSON : {"titre": "titre du document"}', data, mime, max_tokens=200))
except Exception as e:
    print("ERREUR :", type(e).__name__, str(e)[:400])

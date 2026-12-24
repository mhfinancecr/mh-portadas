"""Qué propiedades hay que revisar y con qué estilo: ["slug@estilo", …]. Sin programas extra."""
import json, os, sys
REPO = os.path.abspath(sys.argv[1]); exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'comun.py'), encoding='utf8').read())
E = estilos(); print(json.dumps([x['slug'] + '@' + str(E[x['slug']]) for x in activos() if pendiente(x, E)]))

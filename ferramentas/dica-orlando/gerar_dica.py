#!/usr/bin/env python3
"""Gera o vídeo vertical "Dica de Orlando" (Ronatrip), versão 2 (26/12/2026).

Uso (da raiz do clone): python3 ferramentas/dica-orlando/gerar_dica.py dados.json saida/

O que mudou na v2 (plano aprovado pelo Rod em 26/12/2026): o fundo pode ser vídeo ou foto real, um por
quadro; o quadro final não promete mais "todo dia". Um dados.json da v1 continua funcionando.

dados.json:
{
  "numero": 1,
  "tema": "COMPRAS",
  "fundos": ["a.mp4", "b.mp4", "c.jpg"],   # vídeo ou foto 9:16, um por quadro; se faltar, repete o último
  "fundo": "fundo.png",                     # ou um só para todos (formato antigo)
  "imagem_real": true,                      # true = filmagem ou foto de verdade; false = imagem gerada por IA
  "credito": "Vídeo: Fulano / Pexels",      # opcional; obrigatório quando o índice do banco pedir
  "voz_ia": true,                           # false quando a voz for gravada por uma pessoa
  "narracao": "narracao.mp3",
  "logo": "logo-ronatrip.png",              # versão escura (fundo claro)
  "cortes": [0, 5.2, 10.75, 13.45],         # início de cada quadro, em segundos
  "quadros": [
    {"tipo": "titulo", "titulo": "...", "sub": "..."},
    {"tipo": "numero", "numero": "+6,5%", "linha": "...", "extra": "...", "fonte": "..."},
    {"tipo": "titulo", "titulo": "...", "sub": "..."},
    {"tipo": "final"}
  ],
  "chamada_final": "Dicas de Orlando toda semana",   # opcional
  "whatsapp": "+1 (407) 409-6253"
}
"""
import json, os, subprocess, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

W, H, FPS = 1080, 1920, 30
IVORY = (247, 242, 232)
INK = (51, 48, 44)
OLIVE = (150, 143, 104)
FONT_DIR = os.environ.get("DICA_FONTES") or (os.path.join(os.path.dirname(os.path.abspath(__file__)), "fontes"))


def font(weight, size):
    nomes = {"r": "Inter-Regular.otf", "m": "Inter-Medium.otf", "sb": "Inter-SemiBold.otf",
             "b": "Inter-Bold.otf", "xb": "InterDisplay-ExtraBold.otf", "dsb": "InterDisplay-SemiBold.otf"}
    p = os.path.join(FONT_DIR, nomes[weight])
    if not os.path.exists(p):
        p = os.path.join(FONT_DIR, "Inter-Bold.otf")
    return ImageFont.truetype(p, size)


def quebra(draw, texto, f, largura):
    linhas, atual = [], ""
    for palavra in texto.split():
        teste = (atual + " " + palavra).strip()
        if draw.textlength(teste, font=f) <= largura:
            atual = teste
        else:
            linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    return linhas


# ---------------------------------------------------------------- fundo (vídeo ou foto)
VIDEO = (".mp4", ".mov", ".m4v", ".webm")


def cobrir(im, zoom=1.0):
    """Recorta no centro para 9:16 e aplica o zoom."""
    h, w = im.shape[:2]
    ch = min(h, w * H / W) / zoom; cw = ch * W / H; e = W / cw
    M = np.float32([[e, 0, -(w - cw) / 2 * e], [0, e, -(h - ch) / 2 * e]])
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_CUBIC if e > 1 else cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)


class Fundo:
    def __init__(self, caminho):
        self.video = caminho.lower().endswith(VIDEO)
        if self.video:
            c = cv2.VideoCapture(caminho); self.fps = c.get(cv2.CAP_PROP_FPS) or 30; self.q = []
            while len(self.q) < 12 * self.fps:                    # 12 s bastam para qualquer quadro
                ok, f = c.read()
                if not ok:
                    break
                self.q.append(cobrir(f))
            if not self.q:
                sys.exit("ERRO: vídeo de fundo ilegível: " + caminho)
        else:
            im = ImageOps.exif_transpose(Image.open(caminho)).convert("RGB")
            if im.height > 2600:
                im = im.resize((round(im.width * 2600 / im.height), 2600), Image.LANCZOS)
            self.im = cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)

    def em(self, t, dur):
        if self.video:
            n, k = len(self.q), int(t * self.fps)
            k %= max(1, 2 * n - 2)                                 # vai e volta se o clipe for curto
            return self.q[k if k < n else 2 * n - 2 - k]
        return cobrir(self.im, 1.0 + 0.08 * t / max(dur, .1))


# ---------------------------------------------------------------- textos
def cabecalho(d, num, tema, selo, credito):
    rot = f"DICA DE ORLANDO · Nº {num}"
    f = font("sb", 30)
    tw = d.textlength(rot, font=f)
    x0, y0 = 70, 110
    d.rounded_rectangle((x0, y0, x0 + tw + 56, y0 + 62), radius=31, fill=IVORY + (235,))
    d.text((x0 + 28, y0 + 14), rot, font=f, fill=INK)
    fs = font("m", 24)
    for texto, y in ((selo, y0 + 8), (credito, 1470)):
        if texto:
            sw = d.textlength(texto, font=fs)
            d.rounded_rectangle((W - 70 - sw - 36, y, W - 70, y + 46), radius=23, fill=(0, 0, 0, 110))
            d.text((W - 70 - sw - 18, y + 9), texto, font=fs, fill=(255, 255, 255))


def cartao(d, y, altura):
    d.rounded_rectangle((60, y, W - 60, y + altura), radius=36, fill=IVORY + (238,))


def quadro_titulo(q, num, tema, selo, credito):
    camada = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    cabecalho(d, num, tema, selo, credito)
    ft, fsub, ftema = font("xb", 76), font("r", 40), font("sb", 30)
    lt = quebra(d, q["titulo"], ft, W - 220)
    ls = quebra(d, q.get("sub", ""), fsub, W - 220) if q.get("sub") else []
    alt = 70 + 50 + len(lt) * 92 + (30 + len(ls) * 54 if ls else 0) + 70
    y = 300
    cartao(d, y, alt)
    yy = y + 70
    d.text((110, yy), tema, font=ftema, fill=OLIVE)
    yy += 50
    for l in lt:
        d.text((110, yy), l, font=ft, fill=INK)
        yy += 92
    if ls:
        yy += 30
        for l in ls:
            d.text((110, yy), l, font=fsub, fill=INK)
            yy += 54
    return camada


def quadro_numero(q, num, tema, selo, credito):
    camada = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    cabecalho(d, num, tema, selo, credito)
    fn, fl, fe, ff = font("xb", 190), font("sb", 46), font("r", 42), font("r", 26)
    ll = quebra(d, q["linha"], fl, W - 220)
    le = quebra(d, q.get("extra", ""), fe, W - 220) if q.get("extra") else []
    alt = 60 + 200 + 20 + len(ll) * 60 + (40 + len(le) * 56 if le else 0) + (60 if q.get("fonte") else 0) + 60
    y = 300
    cartao(d, y, alt)
    yy = y + 50
    d.text((100, yy), q["numero"], font=fn, fill=INK)
    yy += 220
    for l in ll:
        d.text((110, yy), l, font=fl, fill=INK)
        yy += 60
    if le:
        yy += 40
        d.line((110, yy - 20, 330, yy - 20), fill=OLIVE, width=4)
        for l in le:
            d.text((110, yy), l, font=fe, fill=INK)
            yy += 56
    if q.get("fonte"):
        yy += 24
        d.text((110, yy), q["fonte"], font=ff, fill=OLIVE)
    return camada


def quadro_final(base, dados, selo):
    fundo = Image.fromarray(cv2.cvtColor(base, cv2.COLOR_BGR2RGB)).filter(ImageFilter.GaussianBlur(18)).convert("RGBA")
    fundo.alpha_composite(Image.new("RGBA", (W, H), IVORY + (215,)))
    d = ImageDraw.Draw(fundo)
    logo = Image.open(dados["logo"]).convert("RGBA")
    lw = 820
    logo = logo.resize((lw, round(logo.height * lw / logo.width)), Image.LANCZOS)
    y = 560
    fundo.alpha_composite(logo, ((W - lw) // 2, y))
    yy = y + logo.height + 110
    for texto, f, cor in [(dados.get("chamada_final", "Dicas de Orlando toda semana"), font("dsb", 56), INK),
                          ("Atendimento em português", font("r", 40), INK),
                          ("WhatsApp " + dados["whatsapp"], font("sb", 44), OLIVE)]:
        tw = d.textlength(texto, font=f)
        d.text(((W - tw) / 2, yy), texto, font=f, fill=cor)
        yy += 86
    if selo:
        fs = font("m", 24)
        d.text(((W - d.textlength(selo, font=fs)) / 2, 1420), selo, font=fs, fill=OLIVE)
    return cv2.cvtColor(np.array(fundo.convert("RGB")), cv2.COLOR_RGB2BGR)


def por(base, camada):
    a = np.array(camada); alfa = a[..., 3]; ys, xs = np.where(alfa > 0)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    al = alfa[y0:y1, x0:x1, None].astype(np.uint16); rgb = a[y0:y1, x0:x1, 2::-1].astype(np.uint16)

    def aplicar(f):
        r = f[y0:y1, x0:x1].astype(np.uint16); f[y0:y1, x0:x1] = ((r * (255 - al) + rgb * al + 127) // 255).astype(np.uint8)
        return f
    return aplicar


# ---------------------------------------------------------------- montagem
def main(dados_path, saida):
    os.makedirs(saida, exist_ok=True)
    base_dir = os.path.dirname(os.path.abspath(dados_path))
    with open(dados_path, encoding="utf-8") as fh:
        dados = json.load(fh)
    ab = lambda p: p if os.path.isabs(p) else os.path.join(base_dir, p)
    dados["narracao"], dados["logo"] = ab(dados["narracao"]), ab(dados["logo"])
    arqs = [ab(p) for p in (dados.get("fundos") or [dados["fundo"]])]
    prontos = {p: Fundo(p) for p in dict.fromkeys(arqs)}
    qs = dados["quadros"]; fundos = [prontos[arqs[min(i, len(arqs) - 1)]] for i in range(len(qs))]
    real, voz = dados.get("imagem_real", False), dados.get("voz_ia", True)
    selo = {(False, True): "Imagem e voz geradas por IA", (True, True): "Voz gerada por IA", (False, False): "Imagem gerada por IA"}.get((real, voz), "")

    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                         "-of", "csv=p=0", dados["narracao"]]).strip())
    total = dur + 0.8
    cortes = [float(c) for c in dados["cortes"]] + [total]
    pinta, fixo = [], {}
    for i, q in enumerate(qs):
        if q["tipo"] == "final":
            fixo[i] = quadro_final(fundos[i].em(0, 1), dados, selo); pinta.append(None)
        else:
            pinta.append(por(None, (quadro_titulo if q["tipo"] == "titulo" else quadro_numero)(q, dados["numero"], dados["tema"], selo, dados.get("credito"))))

    def quadro(i, t):
        return fixo[i] if i in fixo else pinta[i](fundos[i].em(t, cortes[i + 1] - cortes[i]).copy())

    ims = [quadro(i, (cortes[i + 1] - cortes[i]) / 2) for i in range(len(qs))]
    for i, im in enumerate(ims, 1):
        cv2.imwrite(os.path.join(saida, f"q{i}.jpg"), im, [1, 93])
    cv2.imwrite(os.path.join(saida, "quadros.jpg"), np.hstack([cv2.resize(im, (405, 720), interpolation=cv2.INTER_AREA) for im in ims]), [1, 88])

    proc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                             "-i", dados["narracao"], "-af", "apad", "-t", f"{total:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
                             os.path.join(saida, "dica.mp4")], stdin=subprocess.PIPE)
    i = 0
    for n in range(int(total * FPS)):
        t = n / FPS
        while i < len(qs) - 1 and t >= cortes[i + 1]:
            i += 1
        proc.stdin.write(cv2.cvtColor(quadro(i, t - cortes[i]), cv2.COLOR_BGR2RGB).tobytes())
    proc.stdin.close()
    if proc.wait():
        sys.exit("ERRO: o ffmpeg falhou")
    print("ok", round(total, 2), "s")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])

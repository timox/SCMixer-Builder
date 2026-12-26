"""Generate diagnostic variants for the stereo probes in SCMixer 791ff16."""
import hashlib

# The Windows surface reads only bands[31], peak, left and right.
# Never apply this assumption to another version of the display or analyzer.
SOURCE = "791ff16b3949a1d2ced967b742a6d506b8e8aa3c"
SPECTRUM = "336d6e064685f9e298d662a16a6168311b2592c48bc226d5915cb33c1538597e"


def definitions(root, mode):
    source = (root/"sources/engine-sc/lane-spectrum.scd").read_text(encoding="utf-8")
    if hashlib.sha256(source.encode()).hexdigest() != SPECTRUM:
        raise ValueError("Source de la sonde inconnue")
    original = source.split("~mxLaneSpectrumEnsure =")[0]
    start = original.index("    var truePeak =")
    middle = original.index("    var short =")
    end = original.index("    var values =")
    simple = original[:start] + "    var truePeak = -1;\n"
    if mode == "no_true_peak":
        variant = simple + original[middle:]
    elif mode == "levels":
        # Diagnostic only. Preserve the OSC frame width while disabling spectral filters.
        variant = (simple + "    var power = -1;\n    var values = 0.0.dup(31);\n"
                   + original[original.index("    SendReply.kr(tick"):])
    elif mode == "display":
        variant = simple + "    var power = -1;\n" + original[end:]
    else:
        raise ValueError(mode)
    return render(variant, "mx_laneSpectrum_2")


def render(source, name):
    return ("~mxDefName = { |key,width| '" + name + "' };\n" + source +
            '\n~mxLaneSpectrumDef.(2, Array.fill(31, { |i| 1000 * (2 ** ((i - 17) / 3)) }), 15, 48000, 64)'
            '.writeDefFile("SC_SYNTHDEF_PATH".getenv);\n')


def scenario(text, root, mode):
    if mode == "full":
        return text
    if mode in ("display", "no_true_peak", "levels"):
        return text.replace("server.newAllocators;", definitions(root, mode) + "server.newAllocators;")
    if mode == "off":
        return text[:text.index("  var measure =")] + "  var measure = { nil };\n" + text[text.index("  (1..16)"):]
    if mode == "lanes":
        start = text.index("      if((point >= 0)")
        return text[:start] + text[start:].replace("if((point >= 0)", "if(false", 1)
    if mode == "outputs":
        text = scenario(text, root, "lanes")
        start = text.index("    measure.(which, group")
        end = text.index(";", start)
        return text[:start] + r"    if(lane[\kind] == \output) { " + text[start:end] + " }" + text[end:]
    raise ValueError(mode)


def verify_script(root, split=None):
    """Instrument copies of both definitions, tapping the arguments of SendReply."""
    source = (root/"sources/engine-sc/lane-spectrum.scd").read_text(encoding="utf-8")
    reference = render(source.split("~mxLaneSpectrumEnsure =")[0], "reference")
    candidate = definitions(root, "display").replace("'mx_laneSpectrum_2'", "'candidate'")
    # 35 outputs for each probe: tick, 31 bands, peak and both channel levels.
    def tap(text, offset):
        prefix = r"""
~capture = { |tick, path, values|
    if(values.size != 40) { "ERROR: frame length".postln; 1.exit };
    ReplaceOut.ar(OFFSET, K2A.ar([tick] ++ values.copyRange(0,31) ++ values.copyRange(38,39)));
};
"""
        return prefix.replace("OFFSET", str(offset)) + text.replace(
            "SendReply.kr(tick, '/mx/lane-spectrum'", "~capture.(tick, '/mx/lane-spectrum'")
    if split:
        candidate = split.replace("}).add;", '}).writeDefFile("SC_SYNTHDEF_PATH".getenv);')
        nodes = """[0.0, ['/s_new', 'mxp_bands', 101, 1, 0, 'bus', 70, 'bandBus', 0]],
    [0.0, ['/s_new', 'mxp_levels', 102, 1, 0, 'bus', 70, 'bandBus', 0]],
    [0.6, ['/n_run', 101, 0]],
    [1.2, ['/n_run', 101, 1]],"""
    else:
        nodes = "[0.0, ['/s_new', 'candidate', 101, 1, 0, 'bus', 70]],"
    return "(\n" + tap(reference, 0) + tap(candidate, 35) + r"""
Score.write([
    [0.0, ['/s_new', 'reference', 100, 1, 0, 'bus', 70]],
    """ + nodes + r"""
    [2.0, ['/g_freeAll', 0]],
    [2.02, ['/c_set', 0, 0]]
], "BENCH_SCORE".getenv);
"BENCH_OK".postln;
0.exit;
)
"""


def compare(samples, pause=False):
    import math
    frames = 0
    frozen, resumed = set(), set()
    peaks = [0.] * 35
    for i in range(63, 2 * 48000, 64):
        # K2A ramps from its initial value on the first block. The split
        # control bus and the inline signal have different initializers.
        # At sample 64 both paths expose the first completed control value.
        pos = (64 if pause and i == 63 else i) * 70
        original = samples[pos:pos+35]
        candidate = samples[pos+35:pos+70]
        if len(candidate) != 35 or not all(map(math.isfinite, original + candidate)):
            raise ValueError("Mesures absentes ou non finies")
        if pause and i >= 48000 * .59:
            # Allow for the adjacent control block at each score boundary.
            if 48000 * .61 < i < 48000 * 1.19:
                frozen.add(tuple(candidate[1:32]))
            if i > 48000 * 1.21:
                resumed.add(tuple(candidate[1:32]))
            if candidate[0] != original[0] or candidate[32:] != original[32:]:
                raise ValueError("Interruption des vumètres")
        elif original != candidate:
            raise ValueError(f"Mesures différentes au bloc {i//64}")
        frames += original[0] > .5
        peaks = [max(x, abs(y)) for x, y in zip(peaks, original)]
    if frames != 30 or not all(peaks):
        raise ValueError(f"Mesures incomplètes ({frames} impulsions, minimum {min(peaks)})")
    if pause:
        if len(frozen) != 1 or len(resumed) < 500 or not all(max(row[j] for row in resumed) > 0 for j in range(31)):
            raise ValueError(f"Pause ou reprise incorrecte ({len(frozen)}, {len(resumed)})")
        return dict(blocks=1500, ticks=frames, levels_exact=True, bands_before_pause_exact=True,
                    paused=True, resumed=True)
    return dict(blocks=1500, ticks=frames, fields=34, exact=True)


def export_trial(root, work, out, report):
    """Provide the tested analyzer for a separate, local copy only."""
    filename = "mx_laneSpectrum_2.scsyndef"
    original = root/"supercollider/portable/defs"/filename
    variant = work/"defs"/filename
    if not report["same_audio"] or not report["meter_test"]["exact"]:
        return
    if variant.read_bytes() == original.read_bytes():
        raise ValueError("Sonde expérimentale absente")
    trial = out/"essai"
    trial.mkdir()
    (trial/filename).write_bytes(variant.read_bytes())
    (trial/"source.scd").write_text(definitions(root, "display"), encoding="utf-8")
    (trial/"NOTICE.txt").write_text(
        f"Essai local uniquement · {report['build']['modelName']} {report['build']['version']}\n"
        f"ZIP de référence SHA-256 {report['zip_sha256']}\n"
        f"Sonde originale SHA-256 {hashlib.sha256(original.read_bytes()).hexdigest()}\n"
        "Dans une seconde extraction du ZIP de référence, application fermée, remplacez seulement\n"
        f"supercollider/portable/defs/{filename} par le fichier fourni ici.\n"
        "Lancez les deux versions à tour de rôle avec les mêmes réglages MIDI/OSC et ASIO.\n"
        "La variante supprime le calcul de la crête inter-échantillons et de la sonie.\n"
        "Pour revenir en arrière, utilisez l’extraction originale. Ne redistribuez pas cette copie comme release officielle.\n"
        "Source adaptée de SCMixer, engine/sc/lane-spectrum.scd. Voir la licence GPL-3.txt du ZIP.\n",
        encoding="utf-8")

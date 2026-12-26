"""Generate offline-only variants for the stereo probes in SCMixer 791ff16."""
from pathlib import Path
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
    if mode in ("display", "no_true_peak"):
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


def verify_script(root):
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
    return "(\n" + tap(reference, 0) + tap(candidate, 35) + r"""
Score.write([
    [0.0, ['/s_new', 'reference', 100, 1, 0, 'bus', 70]],
    [0.0, ['/s_new', 'candidate', 101, 1, 0, 'bus', 70]],
    [2.0, ['/g_freeAll', 0]],
    [2.02, ['/c_set', 0, 0]]
], "BENCH_SCORE".getenv);
"BENCH_OK".postln;
0.exit;
)
"""


def compare(samples):
    import math
    frames = 0
    peaks = [0.] * 35
    for i in range(63, 2 * 48000, 64):
        pos = i * 70
        original = samples[pos:pos+35]
        candidate = samples[pos+35:pos+70]
        if len(candidate) != 35 or not all(map(math.isfinite, original)) or original != candidate:
            raise ValueError(f"Mesures différentes au bloc {i//64}")
        frames += original[0] > .5
        peaks = [max(x, abs(y)) for x, y in zip(peaks, original)]
    if frames != 30 or not all(peaks):
        raise ValueError(f"Mesures incomplètes ({frames} impulsions, minimum {min(peaks)})")
    return dict(blocks=1500, ticks=frames, fields=34, exact=True)

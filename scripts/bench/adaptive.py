"""Experimental overlay for the disposable Windows build tree only."""
import hashlib
from pathlib import Path
import os
import probes


def once(text, key, replacement):
    if text.count(key) != 1:
        raise ValueError(f"Source incompatible avec l’essai : {key}")
    return text.replace(key, replacement)


WINDOW = r"""
        connect(surface->tabWidget(), &QTabWidget::currentChanged, this,
                [this] { syncSpectra(); }, Qt::QueuedConnection);
        // Retry after engine restarts, UDP loss and nested view changes.
        auto *refresh = new QTimer(this);
        connect(refresh, &QTimer::timeout, this, [this] { syncSpectra(); });
        refresh->start(500);
    }
    QVariantList syncSpectra()
    {
        QVariantList mask;
        for (int i = 0; i < graph::laneCount + graph::pointCount; ++i) {
            auto *view = i < graph::laneCount ? surface->scope.value(i)
                                              : surface->pointScope.value(i - graph::laneCount);
            bool active = view && view->isVisible() && !isMinimized();
            driver.data.spectra[i].store(active, std::memory_order_relaxed);
            mask.append(int(active));
        }
        if (sc)
            sc->send("/mx/spectra", mask);
        return mask;
"""

TEST = r"""
    if (check && app.arguments().contains("--test-tabs")) {
        auto *tabs = w.surface->tabWidget();
        QJsonArray rows;
        for (int pass = 0; pass < 2; ++pass) {
            for (int i = 0; i < tabs->count(); ++i) {
                tabs->setCurrentIndex(i);
                QApplication::processEvents();
                auto mask = QJsonArray::fromVariantList(w.syncSpectra());
                if (pass == 0)
                    rows.append(QJsonObject{{"tab", tabs->tabText(i)}, {"mask", mask}});
                else if (mask != rows.at(i).toObject()["mask"].toArray())
                    return 2;
            }
        }
        QFile file("tabs.json");
        auto bytes = QJsonDocument(rows).toJson();
        return file.open(QIODevice::WriteOnly) && file.write(bytes) == bytes.size() ? 0 : 3;
    }
"""

CONTROL = r"""
setSpectra = { |mask|
  spectra.keysValuesDo { |rank, synth| synth.run(mask[rank] == 1) };
};
own.('/mx/spectra', setSpectra);
build = {"""

NODES = r"""node = Synth(\mxp_levels, [\bus, source, \bandBus, bandBus.index], node, action);
    spectra[rank] = Synth.before(node, \mxp_bands, [\bus, source, \bandBus, bandBus.index]);"""


def split_probes(source):
    if hashlib.sha256(source.encode()).hexdigest() != probes.SPECTRUM:
        raise ValueError("Sonde incompatible")
    # Keep the display variant's meter timing and OSC positions. Only the BPF bank pauses.
    filters = source[source.index("    var values ="):source.index("    SendReply.kr(tick")]
    levels = source[source.index("  SynthDef(name"):source.index("    var truePeak =")]
    levels = once(levels, "name, { |bus|", r"\mxp_levels, { |bus, bandBus|")
    levels += """    var truePeak = -1, power = -1;
    var values = In.kr(bandBus, 31);
"""
    levels += source[source.index("    SendReply.kr(tick"):].split("  });")[0]
    return r"""
  {
    var width = 2, rate = 15, fs = 48000, blockSize = 64;
    var bands = Array.fill(31, { |i| 1000 * (2 ** ((i - 17) / 3)) });
    SynthDef(\mxp_bands, { |bus, bandBus|
      var mid = Mix(Sanitize.ar(In.ar(bus, width))) / width;
""" + filters + """      ReplaceOut.kr(bandBus, values)
    }).add;
""" + levels + """  }).add;
  }.value;
"""


def patch(src, source):
    def edit(file, *changes):
        path = src/file
        text = path.read_text(encoding="utf-8")
        for key, replacement in changes:
            text = once(text, key, replacement)
        path.write_text(text, encoding="utf-8")

    key = "root->insertWidget(root->indexOf(state), surface);"
    edit("Mix.cpp", (key, key + WINDOW), ("w.show();", "w.show();" + TEST),
         ("sc->ready = [this, initial](int) {", "sc->ready = [this, initial](int) {\n            syncSpectra();"))
    edit("MixerSurface.h", ("if (scope[strip])", "if (scope[strip] && scope[strip]->isVisible())"),
         ("if (auto *shown = pointScope.value(point))",
          "if (auto *shown = pointScope.value(point); shown && shown->isVisible())"))
    edit("Audio.h", ("char error[256]{};", """char error[256]{};
    static_assert(std::atomic<bool>::is_always_lock_free);
    std::atomic<bool> spectra[graph::laneCount + graph::pointCount]{};"""))
    edit("Audio.cpp", ("&data.frame[l] : nullptr, nullptr);",
                       "&data.frame[l] : nullptr, nullptr, data.spectra[l].load(std::memory_order_relaxed));"),
         ("&data.point[p] : nullptr,\n                                      nullptr);",
          "&data.point[p] : nullptr, nullptr, data.spectra[graph::laneCount+p].load(std::memory_order_relaxed));"))
    edit("../Probe.h", ("Frame *frame, Loudness *loud)", "Frame *frame, Loudness *loud, bool spectrum = true)"),
         ("bank.feed((l + r)", "if (spectrum) bank.feed((l + r)"))
    defs = '  PathName(folder +/+ "defs")'
    edit("scengine/player.scd", ("var fail, server,", "var spectra = Dictionary.new, setSpectra;\nvar fail, server,"),
         ("build = {", CONTROL), ("var source = bus, node = target;",
                                  "var source = bus, node = target, bandBus = Bus.control(server, 31);"),
         (r"node = Synth(\mx_laneSpectrum_2, [\bus, source], node, action);", NODES),
         (defs, split_probes(source) + defs))


if __name__ == "__main__":
    if os.environ.get("SCMIXER_SHA") != probes.SOURCE or os.environ.get("GITHUB_ACTIONS") != "true":
        raise SystemExit("Réservé au runner temporaire de Builder")
    patch(Path("experiments/qt-faust/portable"), Path("engine/sc/lane-spectrum.scd").read_text(encoding="utf-8"))

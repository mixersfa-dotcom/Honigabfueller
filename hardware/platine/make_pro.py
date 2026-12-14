"""Projektdatei mit Netzklassen (Leiterbahnbreiten) und JLCPCB-tauglichen Regeln."""
import json, os
import design as D
HERE = os.path.dirname(os.path.abspath(__file__))

def write(name="honigabfueller"):
    classes = [{"name": "Default", "clearance": 0.2, "track_width": 0.25, "via_diameter": 0.6, "via_drill": 0.3,
                "microvia_diameter": 0.3, "microvia_drill": 0.1, "diff_pair_width": 0.2, "diff_pair_gap": 0.25,
                "diff_pair_via_gap": 0.25, "wire_width": 6, "bus_width": 12, "line_style": 0, "pcb_color": "rgba(0, 0, 0, 0.000)",
                "schematic_color": "rgba(0, 0, 0, 0.000)"}]
    patterns = []
    for w in sorted(set(D.POWER_NETS.values())):
        cname = f"P{int(round(w * 100)):03d}"
        classes.append({"name": cname, "clearance": 0.2, "track_width": w,
                        "via_diameter": 0.9 if w >= 1 else 0.7, "via_drill": 0.5 if w >= 1 else 0.35,
                        "microvia_diameter": 0.3, "microvia_drill": 0.1, "diff_pair_width": 0.2, "diff_pair_gap": 0.25,
                        "diff_pair_via_gap": 0.25, "wire_width": 6, "bus_width": 12, "line_style": 0,
                        "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)"})
        for n, ww in D.POWER_NETS.items():
            if ww == w and n != "GND": patterns.append({"netclass": cname, "pattern": n})
    # GND hat eine eigene Klasse: wird nicht autogeroutet, sondern über die Kupferflächen verbunden
    classes.append(dict(classes[0], name="GNDPLANE", track_width=0.5, via_diameter=0.6, via_drill=0.3, clearance=0.2))
    patterns.append({"netclass": "GNDPLANE", "pattern": "GND"})
    pro = {
        "board": {"design_settings": {
            "defaults": {"board_outline_line_width": 0.1, "copper_line_width": 0.2, "copper_text_size_h": 1.5,
                         "copper_text_size_v": 1.5, "copper_text_thickness": 0.3, "silk_line_width": 0.12,
                         "silk_text_size_h": 0.8, "silk_text_size_v": 0.8, "silk_text_thickness": 0.12},
            "rules": {"min_clearance": 0.2, "min_track_width": 0.2, "min_via_diameter": 0.5, "min_through_hole_diameter": 0.3,
                      "min_hole_to_hole": 0.5, "min_copper_edge_clearance": 0.25, "min_hole_clearance": 0.25,
                      "min_silk_clearance": 0.0, "min_text_height": 0.8, "min_text_thickness": 0.12,
                      "solder_mask_clearance": 0.05, "solder_mask_min_width": 0.1},
            "rule_severities": {"silk_overlap": "ignore", "silk_over_copper": "ignore", "silk_edge_clearance": "ignore",
                                "lib_footprint_issues": "ignore", "lib_footprint_mismatch": "ignore",
                                "footprint_type_mismatch": "ignore", "text_thickness": "ignore", "text_height": "ignore",
                                "courtyards_overlap": "warning", "starved_thermal": "warning", "via_dangling": "warning", "holes_co_located": "ignore",
                                "drill_out_of_range": "error", "missing_courtyard": "ignore"},
        }},
        "meta": {"filename": name + ".kicad_pro", "version": 1},
        "net_settings": {"classes": classes, "meta": {"version": 3}, "net_colors": None,
                         "netclass_assignments": None, "netclass_patterns": patterns},
        "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
        "pcbnew": {"last_paths": {}},
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [], "text_variables": {},
    }
    json.dump(pro, open(os.path.join(HERE, name + ".kicad_pro"), "w"), indent=2)
    # Bibliothekstabellen für die eigene Bibliothek
    open(os.path.join(HERE, "fp-lib-table"), "w").write(
        '(fp_lib_table\n  (version 7)\n  (lib (name "honig")(type "KiCad")(uri "${KIPRJMOD}/honig.pretty")(options "")(descr "Honigabfüller"))\n)\n')
    open(os.path.join(HERE, "sym-lib-table"), "w").write(
        '(sym_lib_table\n  (version 7)\n  (lib (name "honig")(type "KiCad")(uri "${KIPRJMOD}/honig.kicad_sym")(options "")(descr "Honigabfüller"))\n)\n')

if __name__ == "__main__":
    write(); print("Projekt geschrieben")

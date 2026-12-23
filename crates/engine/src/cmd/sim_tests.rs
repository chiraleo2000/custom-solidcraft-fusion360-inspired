//! Static studies, generative candidates, and the cases that must refuse a result.

use serde_json::{Value, json};

use crate::Session;

fn run(s: &mut Session, id: &str, p: Value) -> Value {
    s.execute(id, &p).unwrap_or_else(|e| panic!("{id} {p}: {e}"))
}

fn rel(got: f64, want: f64) -> f64 {
    (got - want).abs() / want.abs().max(1e-12)
}

fn beam(s: &mut Session) {
    run(s, "solid.box", json!({"length": 100, "width": 10, "height": 10, "body_name": "Beam"}));
}

fn features(s: &Session) -> usize {
    s.doc.features.len()
}

/// Feature: fusion360-feature-parity, Property 24: Analysis leaves geometry unchanged and checks are sound
#[test]
fn property_24_static_solve_leaves_geometry_and_matches_beam_theory() {
    let mut s = Session::default();
    beam(&mut s);
    let before = s.doc.features.clone();
    let bodies = s.model.state().bodies.len();
    let inertia = 10.0 * 1000.0 / 12.0;
    let mut cases = 0usize;
    for i in 1..=100 {
        let force = i as f64 * 5.0;
        let solved = run(&mut s, "sim.static", json!({"name": "S", "body": "Beam", "force": force, "modulus": 200000}));
        let tip = force * 1_000_000.0 / (3.0 * 200_000.0 * inertia);
        let peak = force * 100.0 * 5.0 / inertia;
        assert!(rel(solved["tip_mm"].as_f64().unwrap(), tip) < 1e-6, "{i} {solved}");
        assert!(rel(solved["displacement_max"].as_f64().unwrap(), tip) < 1e-6, "{i}");
        assert!(solved["displacement_min"].as_f64().unwrap().abs() < 1e-8, "{i}");
        assert!(rel(solved["stress_max"].as_f64().unwrap(), peak) < 1e-6, "{i} {solved}");
        assert!(rel(solved["stress_min"].as_f64().unwrap(), -peak) < 1e-6, "{i}");
        assert_eq!(solved["method"], "solidcraft-beam-stiffness");
        let colours = solved["colours"].as_array().unwrap();
        assert!(colours.len() > 2, "{solved}");
        let root = colours.first().unwrap();
        let end = colours.last().unwrap();
        assert!(root[0].as_u64().unwrap() > end[0].as_u64().unwrap(), "root should be redder {colours:?}");
        assert!(end[2].as_u64().unwrap() > root[2].as_u64().unwrap(), "tip should be bluer {colours:?}");
        assert_eq!(s.doc.features, before);
        assert_eq!(s.model.state().bodies.len(), bodies);
        let study = s.doc.studies.iter().find(|study| study.name == "S").unwrap();
        assert!(!study.stale);
        assert_eq!(study.constraints.len(), 1);
        assert_eq!(study.loads.len(), 1);
        cases += 1;
    }
    assert_eq!(cases, 100);
    let samples: Vec<f64> = (0..5).map(|i| i as f64 * 15.0).collect();
    let png = solidcraft_render::result_ramp_png(&samples).expect("ramp");
    assert!(png.starts_with(b"\x89PNG"));
    let path = std::env::temp_dir().join("solidcraft-sim-ramp.png");
    std::fs::write(&path, &png).unwrap();
    let stored = std::fs::read(&path).unwrap();
    assert!(stored.starts_with(b"\x89PNG"));
}

#[test]
fn changing_a_load_marks_the_study_stale_and_a_resolve_updates_it() {
    let mut s = Session::default();
    beam(&mut s);
    run(&mut s, "sim.static", json!({"name": "S", "body": "Beam", "force": 100, "modulus": 200000, "material": "Steel"}));
    let tip = s.doc.studies[0].tip;
    let edited = run(&mut s, "sim.study", json!({"name": "S", "body": "Beam", "force": 200}));
    assert_eq!(edited["stale"], true);
    let study = &s.doc.studies[0];
    assert!(study.stale);
    assert_eq!(study.tip, tip);
    assert_eq!(study.material, "Steel");
    let solved = run(&mut s, "sim.solve", json!({"name": "S"}));
    assert_eq!(solved["method"], "solidcraft-beam-stiffness");
    assert!(!s.doc.studies[0].stale);
    assert!(rel(solved["tip_mm"].as_f64().unwrap(), tip.unwrap() * 2.0) < 1e-6, "{solved}");
}

#[test]
fn under_constrained_unsupported_and_non_box_studies_do_not_invent_stress() {
    let mut s = Session::default();
    beam(&mut s);
    run(&mut s, "sim.study", json!({"name": "Free", "body": "Beam", "kind": "static"}));
    let before = s.doc.to_json();
    let err = s.execute("sim.solve", &json!({"name": "Free"})).unwrap_err();
    assert!(err.to_string().contains("under-constrained"), "{err}");
    assert_eq!(s.doc.to_json(), before);
    assert!(s.doc.studies[0].stress_max.is_none());
    assert!(s.doc.studies[0].method.is_empty());
    run(
        &mut s,
        "sim.study",
        json!({"name": "Axial", "body": "Beam", "constraints": [{"kind": "fixed", "target": "min_x"}], "loads": [{"magnitude": 10, "direction": [1, 0, 0]}]}),
    );
    let axial = run(&mut s, "sim.solve", json!({"name": "Axial"}));
    assert_eq!(axial["method"], "solidcraft-hex-grid");
    assert!(axial["stress_max"].as_f64().unwrap() > 0.0, "{axial}");
    assert_eq!(s.doc.features.len(), 1);
    run(&mut s, "sim.thermal", json!({"body": "Beam", "name": "Heat"}));
    let err = s.execute("sim.solve", &json!({"name": "Heat"})).unwrap_err();
    assert!(err.to_string().contains("not supported yet"), "{err}");
    run(&mut s, "solid.sphere", json!({"radius": 8, "body_name": "Ball"}));
    let before_features = s.doc.features.clone();
    let ball = run(&mut s, "sim.static", json!({"body": "Ball", "force": 10, "elements": 3}));
    assert_eq!(ball["method"], "solidcraft-hex-grid");
    assert!(ball["displacement_max"].as_f64().unwrap() > 0.0, "{ball}");
    assert!(ball["stress_max"].as_f64().unwrap() > 0.0, "{ball}");
    assert_eq!(s.doc.features, before_features);
}

#[test]
fn hostile_sim_and_generative_inputs_leave_the_design_unchanged() {
    let mut s = Session::default();
    beam(&mut s);
    run(&mut s, "sim.static", json!({"name": "S", "body": "Beam", "force": 50}));
    let before = s.doc.to_json();
    let feature_count = features(&s);
    assert!(s.execute("sim.static", &json!({"body": "Beam", "force": f64::NAN})).is_err());
    assert_eq!(s.doc.to_json(), before);
    assert!(s.execute("sim.static", &json!({"body": "Beam", "modulus": f64::INFINITY})).is_err());
    assert_eq!(s.doc.to_json(), before);
    assert!(s.execute("sim.solve", &json!({"name": "S", "elements": 1000})).is_err());
    assert_eq!(s.doc.to_json(), before);
    assert!(!s.doc.studies[0].stale);
    assert!(s.doc.studies[0].tip.is_some());
    let mut constraints = Vec::new();
    for _ in 0..40 {
        constraints.push(json!({"kind": "fixed", "target": "min_x"}));
    }
    assert!(s.execute("sim.study", &json!({"name": "Huge", "body": "Beam", "constraints": constraints})).is_err());
    assert_eq!(s.doc.to_json(), before);
    assert_eq!(features(&s), feature_count);
    run(&mut s, "generative.study", json!({"name": "G", "preserve": ["Beam"], "objective": "mass", "loads": [{"magnitude": 20}]}));
    let before = s.doc.to_json();
    assert!(s.execute("generative.study", &json!({"name": "G", "loads": [{"magnitude": f64::NAN}]})).is_err());
    assert_eq!(s.doc.to_json(), before);
    let mut names = Vec::new();
    for i in 0..40 {
        names.push(format!("B{i}"));
    }
    assert!(s.execute("generative.study", &json!({"preserve": names})).is_err());
    assert_eq!(s.doc.to_json(), before);
    let generated = run(&mut s, "generative.solve", json!({"name": "G"}));
    assert_eq!(generated["method"], "solidcraft-structured-lattice");
    assert!(generated["cells"].as_u64().unwrap() >= 1, "{generated}");
    assert!(!s.doc.generative[0].cells.is_empty());
    assert_eq!(s.doc.features.len(), feature_count);
    assert!(s.model.state().body("Candidate").is_none());
    let promoted = run(&mut s, "generative.promote", json!({"name": "G"}));
    assert_eq!(promoted["method"], "solidcraft-structured-lattice");
    assert!(s.model.state().body("Candidate").is_some());
    assert!(s.doc.features.len() > feature_count);
    let after_promote = s.doc.features.len();
    let again = run(&mut s, "generative.promote", json!({"name": "G"}));
    assert_eq!(again["body"], "Candidate");
    assert_eq!(s.doc.features.len(), after_promote);
}

#[test]
fn an_obstacle_is_kept_out_of_the_candidate_and_old_studies_still_load() {
    let mut s = Session::default();
    run(&mut s, "solid.box", json!({"length": 40, "width": 20, "height": 10, "body_name": "Keep"}));
    run(&mut s, "solid.box", json!({"length": 12, "width": 20, "height": 10, "corner": [28, 0, 0], "body_name": "Block"}));
    let features = s.doc.features.clone();
    run(
        &mut s,
        "generative.study",
        json!({"name": "G", "preserve": ["Keep"], "obstacle": ["Block"], "objective": "stiffness", "loads": [{"kind": "force", "magnitude": 30, "target": "max_x"}]}),
    );
    let generated = run(&mut s, "generative.solve", json!({"name": "G", "elements": 3}));
    assert_eq!(generated["method"], "solidcraft-structured-lattice");
    let end = generated["origin"][0].as_f64().unwrap() + generated["length"].as_f64().unwrap();
    assert!(end <= 28.0 + 1e-6, "{generated}");
    assert!(generated["cells"].as_u64().unwrap() >= 1, "{generated}");
    assert_eq!(s.doc.features, features);
    assert_eq!(s.doc.generative[0].loads.len(), 1);
    run(&mut s, "generative.study", json!({"name": "G", "objective": "mass"}));
    assert!(s.doc.generative[0].stale);
    let err = s.execute("generative.promote", &json!({"name": "G"})).unwrap_err();
    assert!(err.to_string().contains("stale"), "{err}");
    assert_eq!(s.doc.features, features);

    let old = r#"{"name":"S","kind":"static","body":"B","force":1.0,"modulus":2.0,"tip":null,"method":"","stale":true}"#;
    let study: solidcraft_doc::Study = serde_json::from_str(old).unwrap();
    assert!(study.material.is_empty());
    assert!(study.constraints.is_empty());
    assert!(study.loads.is_empty());
    assert!(study.stress_max.is_none());
    let again: solidcraft_doc::Study = serde_json::from_str(&serde_json::to_string(&study).unwrap()).unwrap();
    assert_eq!(study, again);
    let old_gen = r#"{"name":"G","preserve":["Keep"],"obstacle":[],"objective":"mass","method":"","candidate":null}"#;
    let generative: solidcraft_doc::GenerativeStudy = serde_json::from_str(old_gen).unwrap();
    assert!(generative.loads.is_empty());
    assert!(generative.cells.is_empty());
    assert_eq!(generative.length, 0.0);
    assert!(!generative.stale);
}

#[test]
fn a_pinned_only_end_is_under_constrained() {
    let mut s = Session::default();
    beam(&mut s);
    let before = s.doc.to_json();
    let err = s
        .execute(
            "sim.static",
            &json!({"body": "Beam", "constraints": [{"kind": "pin", "target": "min_x"}], "loads": [{"magnitude": 25, "target": "max_x"}]}),
        )
        .unwrap_err();
    assert!(err.to_string().contains("under-constrained"), "{err}");
    assert_eq!(s.doc.to_json(), before);
    assert_eq!(features(&s), 1);
}

#[test]
fn static_stress_reports_strength_von_mises_fos_and_simply_supported() {
    let mut s = Session::default();
    beam(&mut s); // 100 x 10 x 10 mm
    let inertia = 10.0 * 1000.0 / 12.0;

    // Cantilever Steel: low load -> pass, high load -> fail.
    let ok = run(&mut s, "sim.static", json!({"name": "SteelOk", "body": "Beam", "material": "Steel", "force": 100}));
    let expected_b = 100.0 * 100.0 * 5.0 / inertia; // 60 MPa
    assert_eq!(ok["material"], "Steel");
    assert_eq!(ok["yield_mpa"], 250.0);
    assert_eq!(ok["support"], "cantilever");
    assert!(rel(ok["bending_stress_mpa"].as_f64().unwrap(), expected_b) < 1e-6, "{ok}");
    assert!(rel(ok["von_mises_max_mpa"].as_f64().unwrap(), expected_b) < 1e-6, "{ok}");
    assert!(rel(ok["safety_factor"].as_f64().unwrap(), 250.0 / expected_b) < 1e-6, "{ok}");
    assert_eq!(ok["status"], "pass");

    let caution = run(&mut s, "sim.static", json!({"name": "SteelCaution", "body": "Beam", "material": "Steel", "force": 250}));
    assert_eq!(caution["status"], "caution");

    let fail = run(&mut s, "sim.static", json!({"name": "SteelFail", "body": "Beam", "material": "Steel", "force": 600}));
    assert_eq!(fail["status"], "fail");

    // Simply-supported 3-point bending: delta = F L^3 / (48 E I), sigma_b = F L c / (4 I).
    let ss = run(&mut s, "sim.static", json!({"name": "SS", "body": "Beam", "material": "Steel", "support": "simply_supported", "force": 400}));
    let ss_delta = 400.0 * 1_000_000.0 / (48.0 * 200_000.0 * inertia);
    let ss_stress = 400.0 * 100.0 * 5.0 / (4.0 * inertia);
    assert_eq!(ss["method"], "solidcraft-beam-simply-supported");
    assert!(rel(ss["tip_mm"].as_f64().unwrap(), ss_delta) < 1e-6, "{ss}");
    assert!(rel(ss["bending_stress_mpa"].as_f64().unwrap(), ss_stress) < 1e-6, "{ss}");

    // Combined bending + axial + torque Von Mises with custom yield_strength.
    let combo = run(
        &mut s,
        "sim.static",
        json!({
            "name": "Combo",
            "body": "Beam",
            "material": "Aluminum",
            "force": 100,
            "axial_force": 500,
            "torque": 2000,
            "yield_strength": 300
        }),
    );
    let sb: f64 = expected_b;
    let sa: f64 = 500.0 / 100.0; // 5 MPa
    let alpha: f64 = (1.0 / 3.0) * (1.0 - 0.630 * (1.0 - 1.0 / 12.0));
    let tau: f64 = 2000.0 / (alpha * 10.0 * 100.0);
    let vm: f64 = ((sb + sa).powi(2) + 3.0 * tau.powi(2)).sqrt();
    assert_eq!(combo["yield_mpa"], 300.0);
    assert!(rel(combo["axial_stress_mpa"].as_f64().unwrap(), sa) < 1e-6, "{combo}");
    assert!(rel(combo["torsional_stress_mpa"].as_f64().unwrap(), tau) < 1e-6, "{combo}");
    assert!(rel(combo["von_mises_max_mpa"].as_f64().unwrap(), vm) < 1e-6, "{combo}");
    assert!(rel(combo["safety_factor"].as_f64().unwrap(), 300.0 / vm) < 1e-6, "{combo}");

    // Hostile engineering inputs are rejected cleanly without mutating the document.
    let before = s.doc.to_json();
    assert!(s.execute("sim.static", &json!({"body": "Beam", "axial_force": f64::NAN})).is_err());
    assert!(s.execute("sim.static", &json!({"body": "Beam", "torque": f64::INFINITY})).is_err());
    assert!(s.execute("sim.static", &json!({"body": "Beam", "yield_strength": -50})).is_err());
    assert!(s.execute("sim.static", &json!({"body": "Beam", "support": "floating"})).is_err());
    assert_eq!(s.doc.to_json(), before);
}

//! Optional feature coaching. Progress lives on the engine session; this module only draws it.
//! Tours are selected by `CoachingPreference.track` (empty = first solid).

use egui::{RichText, Stroke, vec2};
use serde_json::json;

use crate::SolveApp;
use crate::theme::Tokens;

struct Step {
    text_key: &'static str,
    anchor: Option<&'static str>,
}

const FIRST_SOLID: &[Step] = &[
    Step { text_key: "coaching.step_workspace_tabs", anchor: Some("toolbar:tab.SOLID") },
    Step { text_key: "coaching.step_toolbox", anchor: None },
    Step { text_key: "coaching.step_create_sketch", anchor: Some("toolbar:sketch.create") },
    Step { text_key: "coaching.step_draw_line", anchor: Some("toolbar:sketch.line") },
    Step { text_key: "coaching.step_close_profile", anchor: None },
    Step { text_key: "coaching.step_dimension", anchor: Some("toolbar:sketch.dimension") },
    Step { text_key: "coaching.step_fully_defined", anchor: Some("sketch_palette:auto_constrain") },
    Step { text_key: "coaching.step_finish", anchor: Some("sketch_palette:finish") },
    Step { text_key: "coaching.step_extrude", anchor: Some("toolbar:solid.extrude") },
    Step { text_key: "coaching.step_new_component", anchor: Some("toolbar:component.create") },
    Step { text_key: "coaching.step_activate", anchor: None },
];

const MODIFY: &[Step] = &[
    Step { text_key: "coaching.modify_pick_edges", anchor: None },
    Step { text_key: "coaching.modify_fillet", anchor: Some("toolbar:solid.fillet") },
    Step { text_key: "coaching.modify_chamfer", anchor: Some("toolbar:solid.chamfer") },
    Step { text_key: "coaching.modify_shell", anchor: Some("toolbar:solid.shell") },
    Step { text_key: "coaching.modify_press_pull", anchor: Some("toolbar:solid.press_pull") },
];

const SHEET: &[Step] = &[
    Step { text_key: "coaching.sheet_tab", anchor: Some("toolbar:tab.SHEET METAL") },
    Step { text_key: "coaching.sheet_rules", anchor: Some("toolbar:sheet.rules") },
    Step { text_key: "coaching.sheet_flange", anchor: Some("toolbar:sheet.flange") },
    Step { text_key: "coaching.sheet_flat", anchor: Some("toolbar:sheet.flat_pattern") },
    Step { text_key: "coaching.sheet_unfold", anchor: Some("toolbar:sheet.unfold") },
];

const MOLD: &[Step] = &[
    Step { text_key: "coaching.mold_tab", anchor: Some("toolbar:tab.UTILITIES") },
    Step { text_key: "coaching.mold_box", anchor: Some("toolbar:mold.box") },
    Step { text_key: "coaching.mold_cavity", anchor: Some("toolbar:mold.cavity") },
    Step { text_key: "coaching.mold_split", anchor: Some("toolbar:mold.split") },
    Step { text_key: "coaching.mold_clearance", anchor: Some("toolbar:dfam.clearance") },
];

/// Stable tour ids used by Learn and `ui.coaching.start`.
pub const TRACK_FIRST_SOLID: &str = "first_solid";
pub const TRACK_MODIFY: &str = "modify";
pub const TRACK_SHEET: &str = "sheet";
pub const TRACK_MOLD: &str = "mold";

fn steps_for(track: &str) -> &'static [Step] {
    match track {
        TRACK_MODIFY | "modify_body" => MODIFY,
        TRACK_SHEET | "sheet_metal" => SHEET,
        TRACK_MOLD | "mold_dfam" => MOLD,
        _ => FIRST_SOLID,
    }
}

fn active_steps(app: &SolveApp) -> &'static [Step] {
    steps_for(app.coaching.track.as_str())
}

/// What to draw this frame.
pub struct CoachingView {
    pub text: String,
    pub anchor: Option<&'static str>,
    pub index: usize,
    pub last: bool,
}

pub fn refresh(app: &mut SolveApp) {
    app.coaching = app.session.coaching.clone();
}

/// Enable or disable coaching and keep the mirror in step with the engine.
pub fn toggle(app: &mut SolveApp) {
    let enabled = !app.session.coaching.enabled;
    let steps = active_steps(app).len();
    let _ = app.run("ui.coaching.set", json!({"enabled": enabled, "steps": steps}));
    refresh(app);
}

/// Restart a named tour from step 0 and show the callouts.
pub fn start_track(app: &mut SolveApp, track: &str) {
    let steps = steps_for(track).len();
    let _ = app.run("ui.coaching.start", json!({"track": track, "steps": steps}));
    refresh(app);
}

/// A new design with no features shows how to begin, while coaching is enabled.
pub fn new_document_cue_visible(app: &SolveApp) -> bool {
    app.coaching.enabled && app.session.doc.features.is_empty()
}

pub fn coaching_view(app: &SolveApp) -> Option<CoachingView> {
    let pref = &app.coaching;
    let steps = active_steps(app);
    if !pref.enabled || pref.dismissed || pref.completed || steps.is_empty() {
        return None;
    }
    let index = pref.index.min(steps.len() - 1);
    let step = steps.get(index)?;
    Some(CoachingView { text: app.tr(step.text_key).to_string(), anchor: step.anchor, index, last: index + 1 >= steps.len() })
}

/// Draw the current callout. It covers only its own rectangle.
pub fn show(app: &mut SolveApp, ui: &egui::Ui) {
    refresh(app);
    if new_document_cue_visible(app) {
        let tk = Tokens::get();
        let viewport = ui.max_rect();
        let pos = egui::pos2(viewport.center().x - 140.0, viewport.center().y - 24.0);
        crate::frame::area(egui::Id::new("sc_new_document_cue")).fixed_pos(pos).order(egui::Order::Background).show(ui.ctx(), |ui| {
            ui.label(RichText::new(app.tr("coaching.empty_state_cue")).color(tk.text_dim).size(14.0));
        });
    }
    let Some(view) = coaching_view(app) else { return };
    let tk = Tokens::get();
    let anchor = view.anchor.and_then(crate::scenario::handle_at);
    let viewport = ui.max_rect();
    let pos = anchor
        .map(|p| egui::pos2((p.x + 12.0).min(viewport.right() - 300.0), (p.y + 20.0).min(viewport.bottom() - 110.0)))
        .unwrap_or(egui::pos2((viewport.right() - 300.0).max(viewport.left()), (viewport.bottom() - 130.0).max(viewport.top())));
    let mut advance = false;
    let mut dismiss = false;
    crate::frame::area(egui::Id::new("sc_coaching")).fixed_pos(pos).constrain(true).order(egui::Order::Foreground).show(ui.ctx(), |ui| {
        egui::Frame::new()
            .fill(tk.dialog_bg)
            .stroke(Stroke::new(1.0, tk.dialog_border))
            .inner_margin(egui::Margin::symmetric(10, 8))
            .corner_radius(6.0)
            .show(ui, |ui| {
                ui.set_max_width(280.0);
                ui.label(RichText::new(view.text).color(tk.text).size(13.0));
                ui.add_space(6.0);
                ui.horizontal(|ui| {
                    let next = if view.last { app.tr("coaching.close") } else { app.tr("coaching.next") };
                    if ui.button(RichText::new(next).color(tk.text)).clicked() {
                        advance = true;
                    }
                    if ui.button(RichText::new(app.tr("coaching.dismiss")).color(tk.text_dim)).clicked() {
                        dismiss = true;
                    }
                    let icon = if view.last { "coaching_close" } else { "coaching_next" };
                    let (rect, _) = ui.allocate_exact_size(vec2(16.0, 16.0), egui::Sense::hover());
                    crate::icons::paint(ui.painter(), rect, icon, tk.text, tk.dialog_bg, tk.accent);
                    if dismiss {
                        let (rect, _) = ui.allocate_exact_size(vec2(16.0, 16.0), egui::Sense::hover());
                        crate::icons::paint(ui.painter(), rect, "coaching_dismiss", tk.text_dim, tk.dialog_bg, tk.accent_soft);
                    }
                });
            });
        crate::scenario::publish_handle("coaching_callout", ui.min_rect().center());
    });
    if let Some(anchor) = anchor
        && let Some(callout) = crate::scenario::handle_at("coaching_callout")
    {
        ui.painter().line_segment([anchor, callout], Stroke::new(1.0, tk.accent_soft));
    }
    let steps = json!({"steps": active_steps(app).len()});
    if advance {
        let _ = app.run("ui.coaching.advance", steps);
        refresh(app);
    } else if dismiss {
        let _ = app.run("ui.coaching.dismiss", steps);
        refresh(app);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::scenario::Harness;

    /// Feature: ux-ui-shell-improvements, Property 11: The coaching layer presents the step at its current index
    #[test]
    fn property_11_coaching_presents_the_step_at_its_index() {
        let mut h = Harness::new();
        let mut cases = 0usize;
        for n in 0..120 {
            let index = n % FIRST_SOLID.len();
            h.app.coaching.enabled = true;
            h.app.coaching.dismissed = false;
            h.app.coaching.completed = false;
            h.app.coaching.track.clear();
            h.app.coaching.index = index;
            let view = coaching_view(&h.app).expect("visible");
            assert_eq!(view.index, index);
            assert_eq!(view.text, h.app.tr(FIRST_SOLID[index].text_key));
            assert_eq!(view.anchor, FIRST_SOLID[index].anchor);
            assert_ne!(view.text, FIRST_SOLID[index].text_key, "the step text is translated");
            cases += 1;
        }
        h.app.coaching.dismissed = true;
        assert!(coaching_view(&h.app).is_none());
        h.app.coaching.dismissed = false;
        h.app.coaching.enabled = false;
        assert!(coaching_view(&h.app).is_none());
        assert!(cases >= 100, "property ran {cases} times");
        assert!(FIRST_SOLID.iter().any(|step| step.text_key == "coaching.step_workspace_tabs"));
        assert!(FIRST_SOLID.iter().any(|step| step.text_key == "coaching.step_toolbox"));
        assert!(FIRST_SOLID.iter().any(|step| step.text_key == "coaching.step_extrude"));
        assert!(FIRST_SOLID.iter().any(|step| step.text_key == "coaching.step_fully_defined"));
        assert!(FIRST_SOLID.iter().any(|step| step.text_key == "coaching.step_new_component"));
        assert!(FIRST_SOLID.iter().any(|step| step.text_key == "coaching.step_activate"));
    }

    #[test]
    fn modify_track_uses_its_own_steps() {
        let mut h = Harness::new();
        h.app.coaching.enabled = true;
        h.app.coaching.dismissed = false;
        h.app.coaching.completed = false;
        h.app.coaching.track = TRACK_MODIFY.into();
        h.app.coaching.index = 0;
        let view = coaching_view(&h.app).expect("visible");
        assert_eq!(view.text, h.app.tr("coaching.modify_pick_edges"));
    }

    /// Feature: ux-ui-shell-improvements, Property 25: The new-document cue is shown exactly when the design has no features
    #[test]
    fn property_25_new_document_cue_follows_an_empty_feature_list() {
        let mut empty = Harness::new();
        let mut full = Harness::new();
        full.app.run("solid.box", serde_json::json!({"length": 1, "width": 1, "height": 1})).expect("box");
        let mut cases = 0usize;
        for n in 0..120 {
            let enabled = n % 2 == 0;
            empty.app.coaching.enabled = enabled;
            full.app.coaching.enabled = enabled;
            assert_eq!(new_document_cue_visible(&empty.app), enabled && empty.app.session.doc.features.is_empty());
            assert!(!new_document_cue_visible(&full.app));
            cases += 1;
        }
        assert!(cases >= 100, "property ran {cases} times");
    }
}

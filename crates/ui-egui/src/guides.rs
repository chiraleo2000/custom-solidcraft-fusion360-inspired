//! In-app Learn / Feature Guides: short how-tos and one-click coaching tours.
//! There are no embedded video players; tours highlight the real toolbar and dialogs.

use egui::{RichText, vec2};

use crate::SolveApp;
use crate::coaching::{TRACK_FIRST_SOLID, TRACK_MODIFY, TRACK_MOLD, TRACK_SHEET};
use crate::help::DOCS_URL;
use crate::theme::Tokens;

/// One learnable topic: written steps plus an optional coaching track and docs path.
struct Guide {
    title_key: &'static str,
    blurb_key: &'static str,
    steps_key: &'static str,
    track: Option<&'static str>,
    /// Path under the online book, e.g. `guide/getting-started.html`.
    docs_path: Option<&'static str>,
    /// Command ids that show this tip while their dialog is open.
    commands: &'static [&'static str],
}

const GUIDES: &[Guide] = &[
    Guide {
        title_key: "guides.first_solid.title",
        blurb_key: "guides.first_solid.blurb",
        steps_key: "guides.first_solid.steps",
        track: Some(TRACK_FIRST_SOLID),
        docs_path: Some("guide/getting-started.html"),
        commands: &["sketch.create", "solid.extrude"],
    },
    Guide {
        title_key: "guides.modify.title",
        blurb_key: "guides.modify.blurb",
        steps_key: "guides.modify.steps",
        track: Some(TRACK_MODIFY),
        docs_path: Some("guide/ui-tour.html"),
        commands: &["solid.fillet", "solid.chamfer", "solid.shell", "solid.press_pull"],
    },
    Guide {
        title_key: "guides.sheet.title",
        blurb_key: "guides.sheet.blurb",
        steps_key: "guides.sheet.steps",
        track: Some(TRACK_SHEET),
        docs_path: Some("guide/sheet-metal.html"),
        commands: &["sheet.rules", "sheet.flange", "sheet.flat_pattern", "sheet.unfold"],
    },
    Guide {
        title_key: "guides.mold.title",
        blurb_key: "guides.mold.blurb",
        steps_key: "guides.mold.steps",
        track: Some(TRACK_MOLD),
        docs_path: Some("guide/features.html"),
        commands: &["mold.box", "mold.cavity", "mold.split", "dfam.clearance"],
    },
    Guide {
        title_key: "guides.search.title",
        blurb_key: "guides.search.blurb",
        steps_key: "guides.search.steps",
        track: None,
        docs_path: Some("guide/ui-tour.html"),
        commands: &[],
    },
    Guide {
        title_key: "guides.manual.title",
        blurb_key: "guides.manual.blurb",
        steps_key: "guides.manual.steps",
        track: None,
        docs_path: Some("guide/user-manual.html"),
        commands: &["sim.static"],
    },
    Guide {
        title_key: "guides.tutorials.title",
        blurb_key: "guides.tutorials.blurb",
        steps_key: "guides.tutorials.steps",
        track: None,
        docs_path: Some("guide/model-tutorials.html"),
        commands: &[],
    },
];

#[derive(Default)]
pub struct GuidesState {
    pub open: bool,
}

/// Short tip for an open feature dialog when a Learn topic covers that command.
pub fn dialog_tip(app: &SolveApp, command_id: &str) -> Option<String> {
    for g in GUIDES {
        if g.commands.contains(&command_id) {
            return Some(app.tr(g.blurb_key).to_string());
        }
    }
    None
}

pub fn open(app: &mut SolveApp) {
    app.guides.open = true;
}

/// Learn SolidCraft window: feature how-tos and Start tour buttons.
pub fn show(app: &mut SolveApp, ctx: &egui::Context) {
    if !app.guides.open {
        return;
    }
    let t = Tokens::get();
    let mut open = true;
    let mut start: Option<&'static str> = None;
    let mut docs: Option<&'static str> = None;
    crate::frame::window(ctx, app.tr("guides.window_title"), crate::frame::Width::Wide)
        .id(egui::Id::new("sc_guides"))
        .open(&mut open)
        .default_size(vec2(520.0, 560.0))
        .show(ctx, |ui| {
            ui.label(RichText::new(app.tr("guides.intro")).color(t.text_dim).size(13.0));
            ui.add_space(8.0);
            egui::ScrollArea::vertical().auto_shrink([false, false]).show(ui, |ui| {
                for g in GUIDES {
                    egui::Frame::new()
                        .fill(t.field)
                        .stroke(egui::Stroke::new(1.0, t.border))
                        .inner_margin(egui::Margin::symmetric(12, 10))
                        .corner_radius(6.0)
                        .show(ui, |ui| {
                            ui.set_min_width(ui.available_width());
                            ui.label(RichText::new(app.tr(g.title_key)).strong().size(15.0).color(t.text));
                            ui.label(RichText::new(app.tr(g.blurb_key)).color(t.text_dim).size(12.5));
                            ui.add_space(4.0);
                            for line in app.tr(g.steps_key).lines() {
                                let line = line.trim();
                                if !line.is_empty() {
                                    ui.label(RichText::new(format!("• {line}")).color(t.text).size(12.5));
                                }
                            }
                            ui.add_space(6.0);
                            ui.horizontal(|ui| {
                                if g.track.is_some() && ui.button(app.tr("guides.start_tour")).clicked() {
                                    start = g.track;
                                }
                                if g.docs_path.is_some() && ui.button(app.tr("guides.open_docs")).clicked() {
                                    docs = g.docs_path;
                                }
                            });
                        });
                    ui.add_space(10.0);
                }
            });
        });
    app.guides.open = open;
    if let Some(track) = start {
        app.guides.open = false;
        app.home.open = false;
        crate::coaching::start_track(app, track);
    }
    if let Some(path) = docs {
        let url = format!("{DOCS_URL}{path}");
        ctx.open_url(egui::OpenUrl::new_tab(&url));
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::scenario::Harness;

    #[test]
    fn dialog_tip_prefers_guide_blurb() {
        let h = Harness::new();
        let tip = dialog_tip(&h.app, "solid.extrude").expect("extrude tip");
        assert_eq!(tip, h.app.tr("guides.first_solid.blurb"));
        assert!(dialog_tip(&h.app, "solid.hole").is_none());
    }

    #[test]
    fn every_track_id_is_known() {
        for g in GUIDES {
            if let Some(track) = g.track {
                assert!(matches!(track, TRACK_FIRST_SOLID | TRACK_MODIFY | TRACK_SHEET | TRACK_MOLD));
            }
        }
    }
}

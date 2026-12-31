use mod_api::{self, ClientHost, ClientTickPostEvent, Hooks, RenderGuiPostEvent};
use std::sync::atomic::{AtomicU32, Ordering};

mod pulse;

#[derive(Default)]
struct Mod {
    ticks: AtomicU32,
}

#[mod_api::horizon_mod]
impl Hooks for Mod {
    fn client_tick_post(&self, _: &mut dyn ClientHost, _: &mut ClientTickPostEvent) {
        self.ticks.fetch_add(1, Ordering::Relaxed);
    }

    fn render_gui_post(&self, _: &dyn ClientHost, event: &mut RenderGuiPostEvent<'_>) {
        let tint = pulse::tint(self.ticks.load(Ordering::Relaxed));
        event.draw.fill([8.0, 8.0, 18.0, 8.0], tint);
    }
}

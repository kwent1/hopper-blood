use std::io::{self, BufWriter, Write};
#[path="../../mod/src/pulse.rs"]
mod pulse;

fn main() -> io::Result<()> {
    let mut out = BufWriter::new(io::stdout().lock());
    for tick in (0u32..100000).chain([u32::MAX-2,u32::MAX-1,u32::MAX]) {
        writeln!(out, "{tick} {}", pulse::tint(tick))?;
    }
    out.flush()
}

#[cfg(test)]
mod tests {
    use super::pulse::tint;
    #[test]
    fn phase_boundaries() {
        for (tick, expected) in [(0,0xFF40D060),(39,0xFF40D060),(40,0xFFFFC040),(79,0xFFFFC040),(80,0xFF5080F0),(119,0xFF5080F0),(120,0xFF40D060)] {
            assert_eq!(tint(tick),expected);
        }
    }
    #[test]
    fn periodicity() {
        for tick in 0..100000u32 { assert_eq!(tint(tick),tint(tick+120)); }
    }
    #[test]
    fn wrap_edge() {
        assert_eq!(tint(u32::MAX),tint(u32::MAX%120));
    }
}

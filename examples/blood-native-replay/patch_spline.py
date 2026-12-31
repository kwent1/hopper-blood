#!/usr/bin/env python3
"""Replace only Replay Studio's interpolation interior with the generated kernels."""
from pathlib import Path
import hashlib
import sys
PIN = 'a0db5d0d1bbeb2633aef94ef0d32c6a3bcdd6662883ed6ebc04d972df133d524'

def patched(original: bytes) -> str:
    if hashlib.sha256(original).hexdigest() != PIN:
        raise ValueError('Replay Studio spline source does not match pinned upstream')
    s = original.decode()
    begin = s.index('        let times = [\n')
    end = s.index('\n    }\n\n    /// Points along the path', begin)
    # Preserve original ordering, segment search, endpoint behavior and pose conversion.
    # Encode absent neighbors as a zero row plus an explicit presence flag.
    body = '''        let fields = |k: &CameraKeyframe| [
            k.position[0], k.position[1], k.position[2],
            f64::from(k.yaw), f64::from(k.pitch), f64::from(k.roll), f64::from(k.fov),
        ];
        let k0 = idx.checked_sub(1).map(at);
        let k3 = self.keyframes.get(idx + 2);
        let times = [
            k0.map_or(0.0, |k| f64::from(k.time_ms)),
            f64::from(at(idx).time_ms),
            f64::from(at(idx + 1).time_ms),
            k3.map_or(0.0, |k| f64::from(k.time_ms)),
        ];
        let p = super::replay_logic_generated::interpolate_fields(
            times, k0.map_or([0.0; 7], fields), fields(at(idx)), fields(at(idx + 1)),
            k3.map_or([0.0; 7], fields), k0.is_some(), k3.is_some(), time_ms,
        );
        Some(Pose {
            position: DVec3::new(p[0], p[1], p[2]),
            yaw: p[3] as f32,
            pitch: p[4] as f32,
            roll: p[5] as f32,
            fov: p[6] as f32,
        })'''
    s = s[:begin] + body + s[end:]
    begin = s.index('/// A cubic through points 1 and 2')
    end = s.index('/// The wireframe a keyframe draws:', begin)
    return s[:begin]+s[end:]

if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('patch_spline.py UPSTREAM_SPLINE.rs NEW_OUTPUT.rs')
    with Path(sys.argv[2]).open('x') as f:
        f.write(patched(Path(sys.argv[1]).read_bytes()))

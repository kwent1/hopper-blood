#![allow(dead_code,unused_parens,unused_braces)]
#[path="../../upstream/spline.rs"] mod original;
mod spline_patched;
mod replay_logic_generated;
use original::{CameraKeyframe,CameraTrack};
const N:u64=100_003;
fn key(seed:u64,k:u64)->CameraKeyframe {
    let i=seed*4+k;
    CameraKeyframe {time_ms:[0,1000,2500,5000][k as usize],
      position:[((i*31%1021) as i64-500) as f64/8.0,64.0+(i*11%301) as f64/4.0,((i*73%2047) as i64-1000) as f64/16.0],
      yaw:((i*193%721) as i64-360) as f32,pitch:((i*71%221) as i64-110) as f32,
      roll:((i*127%721) as i64-360) as f32,fov:((i*19%210) as i64-15) as f32}
}
fn from_key(k:&CameraKeyframe)->spline_patched::CameraKeyframe {
    spline_patched::CameraKeyframe{time_ms:k.time_ms,position:k.position,yaw:k.yaw,pitch:k.pitch,roll:k.roll,fov:k.fov}
}
fn row(i:u64)->[f64;7] {
    let keys:Vec<_>=(0..4).map(|k|key(i,k)).collect();
    let t=(i*7919%4999) as f64+0.25;
    let b=spline_patched::CameraTrack{keyframes:keys.iter().map(from_key).collect()};
    let a=CameraTrack{keyframes:keys};
    let x=a.evaluate(t).unwrap(); let y=b.evaluate(t).unwrap();
    let left=[x.position.x,x.position.y,x.position.z,x.yaw.into(),x.pitch.into(),x.roll.into(),x.fov.into()];
    let right=[y.position.x,y.position.y,y.position.z,y.yaw.into(),y.pitch.into(),y.roll.into(),y.fov.into()];
    assert_eq!(left.map(f64::to_bits),right.map(f64::to_bits));
    right
}
fn main() {
    for i in 0..N {let v=row(i);println!("{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}", i,v[0].to_bits(),v[1].to_bits(),v[2].to_bits(),v[3].to_bits(),v[4].to_bits(),v[5].to_bits(),v[6].to_bits());}
}
#[test]
fn actual_original_and_generated_path_agree_on_all_finite_fixture_rows(){for i in 0..N {std::hint::black_box(row(i));}}

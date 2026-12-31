#![allow(dead_code,unused_parens,unused_braces)]
mod replay_logic_generated;
use replay_logic_generated::{hermite,interpolate_fields};
fn key(seed:u64,k:u64)->[f64;7] {
    let i=seed*4+k;
    [((i*31%1021) as i64-500) as f64/8.0,64.0+(i*11%301) as f64/4.0,((i*73%2047) as i64-1000) as f64/16.0,
     ((i*193%721) as i64-360) as f64,((i*71%221) as i64-110) as f64,((i*127%721) as i64-360) as f64,((i*19%210) as i64-15) as f64]
}
fn row(i:u64)->[f64;7] {
    let t=(i*7919%4999) as f64+0.25;
    let z=[0.0;7];let a=key(i,0);let b=key(i,1);let c=key(i,2);let d=key(i,3);
    let mut out=if t<1000.0 {interpolate_fields([0.0,0.0,1000.0,2500.0],z,a,b,c,false,true,t)}
    else if t<2500.0 {interpolate_fields([0.0,1000.0,2500.0,5000.0],a,b,c,d,true,true,t)}
    else {interpolate_fields([1000.0,2500.0,5000.0,0.0],b,c,d,z,true,false,t)};
    for j in 3..7 {out[j]=f64::from(out[j] as f32)}
    out
}
#[test] fn actual_hermite_linear_endpoints_and_missing_neighbors(){
    assert_eq!(hermite([0.0,100.0,200.0,0.0],[0.0,2.0,4.0,0.0],false,false,100.0),2.0);
    assert_eq!(hermite([0.0,100.0,200.0,0.0],[0.0,2.0,4.0,0.0],false,false,150.0),3.0);
    assert_eq!(hermite([0.0,100.0,200.0,0.0],[0.0,2.0,4.0,0.0],false,false,200.0),4.0);
}
#[test] fn actual_replay_seven_channel_interpolation_wraps_angles_and_clamps_pitch_and_fov(){
    let a=[0.0,0.0,0.0,170.0,100.0,-170.0,200.0];let b=[2.0,4.0,8.0,-170.0,110.0,170.0,210.0];
    let out=interpolate_fields([0.0,0.0,100.0,0.0],a,a,b,b,false,false,50.0);
    assert_eq!(out,[1.0,2.0,4.0,180.0,90.0,-180.0,170.0]);
}
#[test] fn finite_deterministic_fixture_rows_always_give_finite_position_and_bounded_pitch_and_fov(){
    for i in 0..1024 {
        let v=row(i);
        assert!(v[0].is_finite()&&v[1].is_finite()&&v[2].is_finite());
        assert!(v[4]>=-90.0&&v[4]<=90.0&&v[6]>=1.0&&v[6]<=170.0);
    }
}

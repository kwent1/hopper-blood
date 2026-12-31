#[path = "../../upstream/checks.rs"]
mod checks;

use checks::*;
use ipnet::IpNet;
use regex::Regex;
use std::{collections::VecDeque, env, net::IpAddr, time::{Duration, Instant}};

const NAMES: [&str; 16] = ["Alice", "Bob007", "ALICE","école", "猫咪42", "a", "", "Fiona", "Smith99", "Raïsa", "#001", "💡", "Abc123x55", "000", "ÉCOLE", "Alice"];
const COMMANDS: [&str; 8] = ["msg hello","minecraft:me waves", "  say hello", "tp 0 64 0","menu","\tteammsg hello","\u{2003}w Alice Hi",""];
const MSGS: [&str; 8] = ["Hello"," hello ","HELLO","Goodbye","école","École","\u{2003}Hello\u{2003}",""];
const IPS: [&str; 14] = ["127.0.0.1","10.0.0.7","172.16.0.1","172.32.0.1","192.168.1.2","169.254.1.2","203.0.113.7","::1","fd00::10","fe80::3","::ffff:10.0.0.8","2001:db8:1:2:aaaa:bbbb:cccc:dddd","fc00::","::ffff:203.0.113.7"];
const RANGES: [&str; 7] = ["10.0.0.0/8","172.16.0.0/12","2001:db8::/32","::1/128","fd00::/8","203.0.113.7/32","192.168.1.0/24"];
const FNV:u64=1099511628211;

fn mix(h:&mut u64,v:u64){*h=(*h^v).wrapping_mul(FNV)}
fn ident(ip:IpAddr)->u64 {
    match ip {
        IpAddr::V4(v)=>u32::from(v) as u64,
        IpAddr::V6(v)=>{let n=u128::from(v); ((n>>64) as u64).rotate_left(1) ^ n as u64 ^ 1u64<<63}
    }
}
fn run(n:u64)->[u64;5] {
    let recent:VecDeque<String>=NAMES.iter().map(|s|s.to_string()).collect();
    let pattern=Regex::new("(?i)^bot|^[0-9]+$").unwrap();
    let ips:Vec<IpAddr>=IPS.iter().map(|s|s.parse().unwrap()).collect();
    let ranges:Vec<IpNet>=RANGES.iter().map(|s|s.parse().unwrap()).collect();
    let mut bucket=Bucket::full(5,Duration::ZERO);
    let mut joins=VecDeque::new();
    let mut times=VecDeque::new();
    let mut sent=VecDeque::new();
    let mut out=[14695981039346656037u64;5];
    for i in 0..n {
        let a=NAMES[(i%16) as usize];let b=NAMES[((i*7+3)%16) as usize];
        let msg=MSGS[((i*3+1)%8) as usize];
        let ip=ips[((i*9+5)%14) as usize];
        let now=Duration::from_nanos(if i%19==0 && i>0 {(i-1)*125000000} else {i*125000000});
        mix(&mut out[0],text_hash(a));mix(&mut out[0],text_hash(&skeleton(a)));mix(&mut out[0],text_hash(msg));
        mix(&mut out[1],distance(a,b) as u64);
        mix(&mut out[1],similar_names(a,&recent,(i%3) as usize) as u64);
        mix(&mut out[1],name_allowed(a,Some(&pattern),2,16) as u64);
        mix(&mut out[2],ident(throttle_key(ip)));
        mix(&mut out[2],local_address(ip) as u64);
        mix(&mut out[2],in_ranges(ip,&ranges) as u64);
        mix(&mut out[3],bucket.take(5,2.5,now) as u64);
        mix(&mut out[3],bucket.is_full(5,2.5,now) as u64);
        mix(&mut out[3],join_spike(&mut joins,6,ip,now) as u64); mix(&mut out[3],joins.len() as u64);
        mix(&mut out[3],within_rate(&mut times,4,Duration::from_secs(1),now) as u64);mix(&mut out[3],times.len() as u64);
        mix(&mut out[3],not_repeated(&mut sent,msg,2,Duration::from_secs(3),now) as u64);mix(&mut out[3],sent.len() as u64);
        mix(&mut out[4],is_message_command(COMMANDS[((i*5+3)%8) as usize]) as u64);
    }
    out
}

fn main(){
    let mut args=env::args().skip(1);
    let n:u64=args.next().as_deref().unwrap_or("1000").parse().unwrap();
    let rounds:u64=args.next().as_deref().unwrap_or("1").parse().unwrap();
    for r in 0..rounds {
        let start=Instant::now();let h=std::hint::black_box(run(std::hint::black_box(n)));
        let ns=start.elapsed().as_nanos();
        println!("{r} {ns} {} {} {} {} {}",h[0],h[1],h[2],h[3],h[4]);
    }
}

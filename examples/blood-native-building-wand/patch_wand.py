#!/usr/bin/env python3
"""Replace exactly pinned Building Wand geometry/range bodies with generated calls."""
import hashlib
from pathlib import Path
SHAPE_PIN='34e518d3dc0b4ae0ffb67cc6bbf0917f803c6ef133c6a79989806438022a8f59'

def check(data,sha):
    if hashlib.sha256(data).hexdigest()!=sha:raise ValueError('Pinned Building Wand source mismatch')
    return data.decode()

def replace_body(s,signature,body):
    start=s.index(signature);begin=s.index('{',start);depth=1;end=begin+1
    while depth:
        if s[end]=='{':depth+=1
        elif s[end]=='}':depth-=1
        end+=1
    return s[:begin+1]+'\n'+body+'\n'+s[begin+1:end-1].split('\n')[-1]+s[end-1:]

def shape(data):
    s=check(data,SHAPE_PIN)
    s=replace_body(s,'fn span(a: i32, b: i32) -> u64','    crate::wand_logic_generated::span(i64::from(a), i64::from(b))')
    s=replace_body(s,'pub fn axes(&self) -> Vec<usize>','''        let out = crate::wand_logic_generated::axes(self.a.map(i64::from), self.b.map(i64::from), self.mode.code() as u64, self.plane.code() as u64);
        out[1..=out[0] as usize].iter().map(|&axis| axis as usize).collect()''')
    s=replace_body(s,'fn dominant_axis(&self) -> usize','        crate::wand_logic_generated::dominant(self.a.map(i64::from), self.b.map(i64::from)) as usize')
    s=replace_body(s,'pub fn len(&self) -> u64','        crate::wand_logic_generated::shape_len(self.a.map(i64::from), self.b.map(i64::from), self.mode.code() as u64, self.plane.code() as u64)')
    s=replace_body(s,'pub fn resized(&self, axis: usize, delta: i32, max: u32) -> Shape','''        let mut out = *self;
        out.b = crate::wand_logic_generated::resized_b(self.a.map(i64::from), self.b.map(i64::from), self.mode.code() as u64, self.plane.code() as u64, axis as u64, i64::from(delta), u64::from(max)).map(|x| x as i32);
        out''')
    s=replace_body(s,'pub fn positions(&self) -> Vec<Pos>','''        let len = self.len();
        if len > MAX_SHAPE { return Vec::new(); }
        let (a, b) = (self.a.map(i64::from), self.b.map(i64::from));
        let (mode, plane) = (self.mode.code() as u64, self.plane.code() as u64);
        (0..len).map(|i| crate::wand_logic_generated::point_at(a, b, mode, plane, i).map(|x| x as i32)).collect()''')
    return s

def plan(data):
    s=check(data,PLAN_PIN)
    return replace_body(s,'pub fn in_range(eye: [f64; 3], pos: Pos, max_distance: u32) -> bool','    crate::wand_logic_generated::in_range(eye, pos.map(i64::from), u64::from(max_distance))')

PLAN_PIN='b7afb268f0ea0ced442cdd940fb46990f8da83ecfbfd56dca5f18b99f44e0147'

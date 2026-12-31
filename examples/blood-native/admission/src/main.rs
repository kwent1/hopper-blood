use std::{path::Path, process::ExitCode};
use horizon_mod_package::{Package, index::native::Bundle};
fn run(root: &Path, out: &Path) -> Result<(), String> {
    let package = Package::read(root)?;
    if !package.is_native() { return Err("not native".into()); }
    let bytes = Package::pack_directory(root)?;
    std::fs::write(out, bytes).map_err(|e|e.to_string())?;
    let packed = Package::read(out)?;
    let bundle = Bundle::read(out)?;
    if !packed.is_native() { return Err("archive not native".into()); }
    let files: Vec<&str> = bundle.files.keys().map(String::as_str).collect();
    let required = ["Cargo.toml","horizon-mod.toml","src/lib.rs","src/pulse.rs"];
    for file in required {
        if !files.contains(&file) { return Err(format!("missing {file}")); }
    }
    if files.iter().any(|file| !matches!(*file,"Cargo.toml"|"Cargo.lock"|"horizon-mod.toml"|"src/lib.rs"|"src/pulse.rs"|"README.md"|"LICENSE"|"NOTICE")) {
        return Err(format!("unexpected files: {files:?}"));
    }
    println!("Package::read(project)=OK, Package::pack_directory=OK, Package::read(.hmod)=OK, Bundle::read=OK; native id={}, files={files:?}", bundle.manifest.id);
    Ok(())
}
fn main()->ExitCode {
    let mut a=std::env::args_os().skip(1);
    let root=a.next().expect("source folder");
    let out=a.next().expect("output");
    match run(Path::new(&root),Path::new(&out)) {
        Ok(())=>ExitCode::SUCCESS,
        Err(e)=>{eprintln!("{e}");ExitCode::FAILURE}
    }
}

#![forbid(unsafe_code)]

use otto_components::{RuntimePack, components, verify};
use std::fs;
use std::io;
use std::path::Path;
use std::process::Command;

fn run(command: &mut Command) -> io::Result<()> {
    let status = command.status()?;
    if !status.success() {
        return Err(io::Error::other(format!(
            "{:?} failed with {status}",
            command.get_program()
        )));
    }
    Ok(())
}

fn prepare_sdk(root: &Path) -> Result<(), Box<dyn std::error::Error>> {
    if !cfg!(all(
        target_os = "linux",
        target_arch = "x86_64",
        target_env = "gnu"
    )) {
        return Err("Use x86-64 Linux or WSL2 with glibc for the native engine".into());
    }
    let release = components()?.copilot;
    let asset = &release.linux;
    let cache = root.join("build/components");
    fs::create_dir_all(&cache)?;
    let archive = cache.join(&asset.archive);
    if !archive.try_exists()? {
        let url = format!(
            "https://github.com/github/copilot-cli/releases/download/v{}/{}",
            release.version, asset.archive
        );
        let partial = tempfile::NamedTempFile::new_in(&cache)?;
        run(Command::new("curl")
            .args(["-fsSL", "--retry", "3", &url, "-o"])
            .arg(partial.path()))?;
        verify(partial.path(), &asset.sha256)?;
        partial.persist_noclobber(&archive)?;
    } else {
        verify(&archive, &asset.sha256)?;
    }
    let dest = release.directory(&cache);
    if !dest.try_exists()? {
        let stage = tempfile::tempdir_in(&cache)?;
        run(Command::new("tar")
            .arg("-xzf")
            .arg(&archive)
            .arg("-C")
            .arg(stage.path()))?;
        RuntimePack::load(stage.path())?;
        fs::rename(stage.path(), &dest)?;
    } else {
        RuntimePack::load(&dest)?;
    }
    println!("Verified Copilot runtime: {}", dest.display());
    Ok(())
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).parent().unwrap();
    let args: Vec<_> = std::env::args().skip(1).collect();
    if args == ["prepare", "sdk"] {
        return prepare_sdk(root);
    }
    Err("Usage: cargo xtask prepare sdk".into())
}

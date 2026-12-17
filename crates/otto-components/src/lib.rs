//! The build tool and the host consume the same pinned component identities.
#![forbid(unsafe_code)]

use serde::Deserialize;
use sha2::{Digest, Sha256};
use std::fs::File;
use std::io;
use std::path::{Path, PathBuf};

#[derive(Deserialize)]
pub struct Components {
    pub copilot: Copilot,
}

#[derive(Deserialize)]
pub struct Copilot {
    pub version: String,
    #[serde(rename = "linux-x64")]
    pub linux: Asset,
}

#[derive(Deserialize)]
pub struct Asset {
    pub archive: String,
    pub sha256: String,
    library_sha256: String,
    launcher_sha256: String,
    license_sha256: String,
}

pub fn components() -> io::Result<Components> {
    serde_json::from_str(include_str!("../../../release/components.lock"))
        .map_err(|err| io::Error::new(io::ErrorKind::InvalidData, err))
}

pub fn verify(path: &Path, expected: &str) -> io::Result<()> {
    if !path.symlink_metadata()?.is_file() {
        return Err(io::Error::new(
            io::ErrorKind::InvalidData,
            "Expected a regular file",
        ));
    }
    let mut hash = Sha256::new();
    io::copy(&mut File::open(path)?, &mut hash)?;
    if format!("{:x}", hash.finalize()) != expected {
        return Err(io::Error::new(
            io::ErrorKind::InvalidData,
            format!("Component hash mismatch: {}", path.display()),
        ));
    }
    Ok(())
}

impl Copilot {
    pub fn directory(&self, cache: &Path) -> PathBuf {
        cache.join(format!("copilot-{}", self.version))
    }
}

#[derive(Debug)]
pub struct RuntimePack(PathBuf);

impl RuntimePack {
    pub fn load(root: &Path) -> io::Result<Self> {
        if !cfg!(all(
            target_os = "linux",
            target_arch = "x86_64",
            target_env = "gnu"
        )) {
            return Err(io::Error::new(
                io::ErrorKind::Unsupported,
                "Use x86-64 Linux or WSL2 with glibc",
            ));
        }
        let package = root.canonicalize()?.join("package");
        let native = package.join("prebuilds/linux-x64");
        if native.canonicalize()? != native {
            return Err(io::Error::new(
                io::ErrorKind::InvalidData,
                "Linked runtime directory",
            ));
        }
        let pins = components()?.copilot.linux;
        let library = native.join("runtime.node");
        verify(&library, &pins.library_sha256)?;
        verify(&native.join("copilot-runtime"), &pins.launcher_sha256)?;
        verify(&package.join("LICENSE.md"), &pins.license_sha256)?;
        Ok(Self(library))
    }

    pub fn library(&self) -> &Path {
        &self.0
    }
}

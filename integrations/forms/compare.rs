//! Differential oracle. Exercise the runtime E1 enums against the same C17 values.
//! No renderer, identity store or asset admission.
use finalverse_embodiment::universal::{Archetype, LocomotionMode, compatible};
use std::ffi::{CString, c_char};
unsafe extern "C" {
    fn kq_role(kind: *const c_char) -> u32;
}
fn main() {
    for (name, expected, form) in [
        (
            "carrier",
            17,
            Some((Archetype::Humanoid, LocomotionMode::Walk)),
        ),
        (
            "echo",
            18,
            Some((Archetype::FloatingSpirit, LocomotionMode::Fly)),
        ),
        (
            "rooted",
            20,
            Some((Archetype::NatureElemental, LocomotionMode::Rooted)),
        ),
        ("porter", 24, None),
        ("unsupported", 0, None),
    ] {
        let k = CString::new(name).unwrap();
        let mask = unsafe { kq_role(k.as_ptr()) };
        assert_eq!(mask, expected);
        if let Some((archetype, mode)) = form {
            assert!(compatible(archetype, mode, false));
            assert!(!compatible(archetype, LocomotionMode::Manifest, false));
        }
        println!("{name} {mask} {form:?}");
    }
}

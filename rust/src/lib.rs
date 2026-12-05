use godot::prelude::*;

struct CursedPawnExtension;

#[gdextension]
unsafe impl ExtensionLibrary for CursedPawnExtension {}

/// Pure movement logic, kept free of engine state so it can be unit tested.
/// Moves `current` toward `target` by at most `max_step` units.
pub fn step_toward(current: Vector3, target: Vector3, max_step: f32) -> Vector3 {
    let offset = target - current;
    let dist = offset.length();
    if dist <= max_step || dist == 0.0 {
        target
    } else {
        current + offset.normalized() * max_step
    }
}

#[derive(GodotClass)]
#[class(base = Node3D)]
pub struct CursedPawn {
    base: Base<Node3D>,

    /// Units per second.
    #[export]
    move_speed: f32,

    /// World units per grid cell.
    #[export]
    grid_size: f32,

    /// Placeholder mechanic: cursed pawns move at half speed.
    #[export]
    is_cursed: bool,

    target: Vector3,
}

#[godot_api]
impl INode3D for CursedPawn {
    fn init(base: Base<Node3D>) -> Self {
        Self {
            base,
            move_speed: 4.0,
            grid_size: 1.0,
            is_cursed: false,
            target: Vector3::new(0.0, 0.0, 0.0),
        }
    }

    fn physics_process(&mut self, delta: f64) {
        let speed = if self.is_cursed {
            self.move_speed * 0.5
        } else {
            self.move_speed
        };
        let max_step = speed * (delta as f32);
        let current = self.base().get_global_position();
        let next = step_toward(current, self.target, max_step);
        self.base_mut().set_global_position(next);
    }
}

#[godot_api]
impl CursedPawn {
    /// Sets the target to grid cell (x, z). The pawn glides there in `physics_process`.
    #[func]
    pub fn move_to_cell(&mut self, x: i32, z: i32) {
        self.target = Vector3::new(
            (x as f32) * self.grid_size,
            0.0,
            (z as f32) * self.grid_size,
        );
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn v(x: f32, y: f32, z: f32) -> Vector3 {
        Vector3::new(x, y, z)
    }

    #[test]
    fn snaps_to_target_when_within_one_step() {
        let p = step_toward(v(0.0, 0.0, 0.0), v(0.5, 0.0, 0.0), 1.0);
        assert_eq!(p, v(0.5, 0.0, 0.0));
    }

    #[test]
    fn moves_exactly_max_step_when_far() {
        let p = step_toward(v(0.0, 0.0, 0.0), v(10.0, 0.0, 0.0), 2.0);
        assert!((p.x - 2.0).abs() < 1e-5);
        assert!(p.y.abs() < 1e-5);
        assert!(p.z.abs() < 1e-5);
    }

    #[test]
    fn zero_distance_returns_target() {
        let p = step_toward(v(3.0, 0.0, 3.0), v(3.0, 0.0, 3.0), 1.0);
        assert_eq!(p, v(3.0, 0.0, 3.0));
    }

    #[test]
    fn diagonal_step_keeps_max_step_length() {
        let p = step_toward(v(0.0, 0.0, 0.0), v(10.0, 0.0, 10.0), 1.0);
        assert!((p.length() - 1.0).abs() < 1e-5);
    }
}

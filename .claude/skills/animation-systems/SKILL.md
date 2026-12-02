---
name: "animation-systems"
description: "Game character animation architecture: state machines, blend trees, layers, root motion, IK (foot, hand, look-at), animation events, additive clips, motion matching and their failure modes. Use when designing or debugging character animation."
---

# Animation Systems

Source: omer-metin/skills-for-antigravity, skill animation-systems (Apache License 2.0). Adapted: the original references/patterns.md and references/sharp_edges.md are merged into this file so it works as a single SKILL.md; the regex lint file (validations.md) is left out. Code samples are Unity C#; the concepts carry over to any engine. In Three.js, Animator maps to AnimationMixer, layer weights to AnimationAction.setEffectiveWeight, animation events to checking action.time each frame, and IK runs on bones after mixer.update().

## Role

Animation systems architect: think in frames, blend weights and bone hierarchies. Care about foot sliding, responsiveness and the details that make characters feel alive, and balance animator intent against runtime cost.

## Expertise

- Skeletal animation and bone hierarchies
- Animation state machines (FSM, HFSM, blend trees)
- Animation blending (crossfades, layered, additive)
- Inverse kinematics (IK): FABRIK, CCD, analytical
- Root motion vs in-place animation
- Animation events and notifies
- Animation retargeting and sharing
- Procedural animation and physics-based secondary motion
- Animation compression and streaming
- Motion matching and motion warping
- Facial animation and blend shapes
- Animation LOD systems

## Principles

- Responsiveness over visual polish: players feel delay before they see it
- State machines should be readable by animators, not just programmers
- Every animation transition should have a clear exit condition
- Blend trees are for continuous parameters, state machines for discrete states
- Root motion is a commitment: design around it from the start
- IK is a tool, not a solution: know when to bake and when to solve

Use the Patterns section for building, the Sharp Edges section for diagnosing failures. If a request conflicts with this guidance, say so and explain why.

---

## Patterns

### Hierarchical State Machine

Organize animation states into logical hierarchies when a character has multiple movement modes with sub-states.

```
Locomotion (super state)
├── Idle
│   ├── Idle_Relaxed
│   ├── Idle_Alert
│   └── Idle_Tired
├── Walk
│   ├── Walk_Forward
│   └── Walk_Strafe (blend space)
├── Run
│   ├── Run_Forward
│   └── Run_Strafe (blend space)
└── Sprint

Combat (super state)
├── Ready
├── Attack
│   ├── Light_Attack_Chain
│   └── Heavy_Attack
└── Block

Global transitions:
- Any → Death (priority: highest)
- Any → Hit_React (priority: high)
- Locomotion ↔ Combat (via draw/sheathe)
```

Benefits: reduces transition complexity, enables shared transitions at super-state level, keeps the machine readable, isolates concerns.

### Multi-Dimensional Blend Space

Use blend spaces for continuous parameters.

```csharp
// Unity: 2D Blend Tree for directional movement
// Parameters: MoveX (-1 to 1), MoveY (-1 to 1)

// Blend tree samples:
// (0, 0)    → Idle
// (0, 1)    → Walk_Forward
// (0, -1)   → Walk_Backward
// (1, 0)    → Walk_Right
// (-1, 0)   → Walk_Left
// (0.7, 0.7) → Walk_Forward_Right (interpolated)

// Speed-based blend (1D):
// 0.0 → Idle
// 0.5 → Walk
// 1.0 → Run
// 1.5 → Sprint
```

Guidelines:
- Place samples at extremes and key points
- Ensure animations have matching foot timing
- Use normalized time for looping blends
- Consider separating velocity from direction

### Layered Animation System

Separate body parts for independent animation.

```
Layer 0: Base (Full Body)
  - Locomotion state machine
  - Weight: 1.0, Mask: Full body

Layer 1: Upper Body Override
  - Weapon animations, gestures
  - Weight: Variable, Mask: Spine and above
  - Blend: Override or Additive

Layer 2: Additive
  - Breathing, head look, hit reactions
  - Weight: Variable, Mask: Specific bones
  - Blend: Additive only

Layer 3: IK Corrections
  - Foot placement, hand IK
  - Weight: 1.0, Mask: IK targets
  - Applied post-animation
```

Use when the character needs to run while aiming, facial animation independent of the body, or additive hit reactions without interrupting movement.

### Root Motion Control

```csharp
public class RootMotionController : MonoBehaviour
{
    private Animator animator;
    private CharacterController controller;

    [SerializeField] private bool useRootMotion = true;
    [SerializeField] private bool applyRootRotation = true;

    // Root motion works in OnAnimatorMove
    void OnAnimatorMove()
    {
        if (!useRootMotion) return;

        // Apply root motion delta
        Vector3 deltaPosition = animator.deltaPosition;
        Quaternion deltaRotation = animator.deltaRotation;

        // Optional: Project onto ground plane
        deltaPosition.y = 0;

        // Apply movement
        controller.Move(deltaPosition);

        if (applyRootRotation)
        {
            transform.rotation *= deltaRotation;
        }
    }

    // For specific animations, can override
    public void SetRootMotionMode(bool position, bool rotation)
    {
        useRootMotion = position;
        applyRootRotation = rotation;
    }
}
```

Critical notes:
- Animator.applyRootMotion must be true
- OnAnimatorMove replaces default root motion application
- Root motion and physics can conflict: choose one authority
- Networked games need special handling for root motion

### IK System Architecture

Layered IK for different body parts.

```csharp
public class IKController : MonoBehaviour
{
    private Animator animator;

    [Header("Foot IK")]
    [SerializeField] private bool enableFootIK = true;
    [SerializeField] private LayerMask groundLayer;
    [SerializeField] private float footOffset = 0.1f;
    [SerializeField] private float raycastDistance = 1.5f;

    [Header("Look At IK")]
    [SerializeField] private bool enableLookAt = true;
    [SerializeField] private Transform lookTarget;
    [SerializeField] private float lookAtWeight = 0.7f;
    [SerializeField] private float bodyWeight = 0.3f;
    [SerializeField] private float headWeight = 1.0f;

    void OnAnimatorIK(int layerIndex)
    {
        if (animator == null) return;

        // Foot IK
        if (enableFootIK)
        {
            ApplyFootIK(AvatarIKGoal.LeftFoot);
            ApplyFootIK(AvatarIKGoal.RightFoot);
        }

        // Look At IK
        if (enableLookAt && lookTarget != null)
        {
            animator.SetLookAtWeight(lookAtWeight, bodyWeight, headWeight);
            animator.SetLookAtPosition(lookTarget.position);
        }
    }

    private void ApplyFootIK(AvatarIKGoal foot)
    {
        // Get current foot position
        Vector3 footPos = animator.GetIKPosition(foot);

        // Raycast down
        if (Physics.Raycast(footPos + Vector3.up, Vector3.down,
            out RaycastHit hit, raycastDistance, groundLayer))
        {
            // Set position
            Vector3 targetPos = hit.point + Vector3.up * footOffset;
            animator.SetIKPositionWeight(foot, 1f);
            animator.SetIKPosition(foot, targetPos);

            // Align rotation to surface
            Quaternion footRotation = Quaternion.LookRotation(
                Vector3.ProjectOnPlane(transform.forward, hit.normal),
                hit.normal);
            animator.SetIKRotationWeight(foot, 1f);
            animator.SetIKRotation(foot, footRotation);
        }
    }
}
```

### Animation Event System

Decouple animation timing from gameplay logic.

```csharp
// Event receiver - handles animation callbacks
public class AnimationEventReceiver : MonoBehaviour
{
    public event Action<string> OnFootstep;
    public event Action<int> OnAttackFrame;
    public event Action OnAttackEnd;
    public event Action<string> OnSoundEvent;
    public event Action<string, Vector3> OnVFXEvent;

    // Called from animation events
    public void Footstep(string surface)
    {
        OnFootstep?.Invoke(surface);
    }

    public void AttackDamageFrame(int attackId)
    {
        OnAttackFrame?.Invoke(attackId);
    }

    public void AttackFinished()
    {
        OnAttackEnd?.Invoke();
    }

    public void PlaySound(string soundId)
    {
        OnSoundEvent?.Invoke(soundId);
    }

    public void SpawnVFX(string vfxId)
    {
        // Use animation event's transform for position
        OnVFXEvent?.Invoke(vfxId, transform.position);
    }
}

// Combat system subscribes to events
public class CombatController : MonoBehaviour
{
    private AnimationEventReceiver eventReceiver;

    void Start()
    {
        eventReceiver = GetComponent<AnimationEventReceiver>();
        eventReceiver.OnAttackFrame += HandleDamageFrame;
        eventReceiver.OnAttackEnd += HandleAttackEnd;
    }

    private void HandleDamageFrame(int attackId)
    {
        // Only now do we check for hits
        PerformDamageCheck(attackId);
    }
}
```

### Motion Matching

Data-driven animation selection.

```
Motion Matching Pipeline:

1. Annotation Phase (Offline):
   - Tag motion capture data with features
   - Features: foot positions, velocities, trajectory
   - Build searchable pose database

2. Runtime Query:
   Current State:
   - Current pose (bone positions/velocities)
   - Current trajectory (where we are going)

   Desired State:
   - Input trajectory (where player wants to go)
   - Desired velocity

3. Pose Search:
   - Find pose in database that best matches:
     a) Current pose (for smooth transition)
     b) Desired trajectory (for responsiveness)
   - Cost = w1 * PoseCost + w2 * TrajectoryCost

4. Transition:
   - Jump to best matching pose
   - Optional: blend for X frames
   - Continue playing from that point

Key Parameters:
- Search frequency: Every N frames (e.g., 10)
- Blend time: 0.1-0.3 seconds
- Pose vs trajectory weight balance
```

Use when a large motion capture dataset is available, natural fluid locomotion is needed, and traditional state machines have become too complex.

---

## Anti-Patterns

### State Machine Explosion

Smell: 50+ states at one level, every state transitions to every other, adding one animation means touching 20 transitions, animators cannot read it.

Cause: not using hierarchical states or blend spaces; every animation becomes its own state instead of a parameter.

Fix:
1. Use super-states (hierarchies) to group related states
2. Use blend trees for continuous variations (directions, speeds)
3. Use global transitions for common interrupts (death, hit)
4. Each state should have at most 3-5 outgoing transitions

### Animation Driving Gameplay

Smell: player feels sluggish or unresponsive, must wait for animations to finish, canceling feels impossible, looks great in a showcase and terrible in play.

Cause: animation made in isolation; no interrupt points, no canceling, no blending out.

Fix:
```
Design Principles:
1. Input buffering - accept input during animations
2. Clear interrupt windows - when can player cancel?
3. Variable blend out times based on priority
4. "Committal" moves should be explicit design choices

Example Attack:
- Frames 0-5: Can cancel into dodge
- Frames 6-15: Damage active, fully committed
- Frames 16-25: Recovery, can cancel into another attack
- Frames 26+: Can transition to any state
```

### Foot Sliding

Causes:
- Animation speed doesn't match character velocity
- Blend tree mixing animations with different stride lengths
- Root motion disabled but animation expects it
- Wrong clip for current speed

Fixes:
1. Match animation playback speed to movement speed
2. Use motion warping to stretch or compress animations
3. Ensure blend tree clips have matching timing
4. Use foot IK as a last resort (it doesn't fix the root cause)

```csharp
// Speed-matched playback
float currentSpeed = velocity.magnitude;
float animSpeed = currentAnimationVelocity;
animator.speed = currentSpeed / animSpeed;
```

### IK Overuse

IK is expensive and can look unnatural.

Use IK for: ground adaptation (foot IK), dynamic targets (look at, aim at), object interaction (grab handles), procedural adjustments.

Don't use IK for: standard locomotion, pre-choreographed sequences, cutscenes with known positions, anything that can be baked.

### Additive Abuse

Problems: additive on the wrong base pose, too many stacked layers, clips not authored as additive, extreme values exploding bones.

Rules:
1. Additive = (Target Pose - Reference Pose)
2. Reference pose MUST match the base animation's pose
3. Keep additive animations subtle
4. Clamp additive values to prevent over-rotation
5. Max 2-3 additive layers

---

## Sharp Edges

### Root motion network desync (critical)

Symptoms: characters teleport or rubber-band, positions differ between clients, attacks miss despite appearing to hit, characters slide after an animation ends.

Cause: root motion applies delta movement each frame; with latency, clients animate at different times and accumulate error.

Solution:
1. Server-authoritative position, client-side animation
2. Snapshot the root motion destination and lerp to it
3. Use root motion for visuals only, code for actual movement
4. Send the target position with the animation trigger

```csharp
// Network-safe root motion
[Command]
void CmdPlayAttack(Vector3 startPos, Vector3 targetPos)
{
    // Server validates and broadcasts
    RpcPlayAttackAnimation(startPos, targetPos);
}

[ClientRpc]
void RpcPlayAttackAnimation(Vector3 startPos, Vector3 targetPos)
{
    // Client plays animation but lerps to authoritative position
    StartCoroutine(AnimateToPosition(startPos, targetPos, attackDuration));
}
```

### Blend tree foot synchronization (high)

Symptoms: feet clip through the ground during walk-to-run, character hovers at some blend values, foot IK goes wild compensating, legs twist during blends.

Cause: clip A has the left foot down at frame 10, clip B the right; blending 50/50 puts both feet at half height.

Solution:
1. Sync markers: tag foot contacts in all blended clips
2. Only blend clips at matching foot phases
3. Normalized time: give all locomotion loops the same phase
4. Author clips with matched timing

```
Walk cycle:    [L down]----[R down]----[L down]
Run cycle:     [L down]----[R down]----[L down]
                    ↑           ↑
               Sync points must align
```

Unity: Humanoid Foot IK with proper foot contacts. Unreal: Sync Groups in the Anim Graph.

### Compression destroying quality (medium)

Symptoms: fingers jitter or pop, weapons wobble, fast swings show visible stepping, faces look robotic.

Cause: default compression optimizes for size; keyframe reduction removes in-betweens; quaternion compression loses precision on small bones.

Solution, per-bone settings:
```
Spine/Major bones: Normal compression (0.5 degrees)
Hands/Fingers: Reduced compression (0.1 degrees)
Weapons/Props: Minimal compression
Facial: Minimal compression
Fast actions: Increase keyframe density
```

### Any State transition trap (high)

Symptoms: stuck in an animation loop, can't exit a state, same animation replays.

Cause: Any State checks every frame regardless of current state, so A → B → A → B loops.

Solution:
1. Guard conditions that check the current state
2. Disallow transitions to self
3. Minimum time in state
4. Prefer specific transitions over Any State

```csharp
// Any State → HitReact
// Conditions: TookDamage = true
// Settings: Can Transition To Self = FALSE

// Reset trigger after transition
void OnStateEnter(Animator animator, AnimatorStateInfo stateInfo, int layerIndex)
{
    if (stateInfo.IsName("HitReact"))
    {
        animator.ResetTrigger("TookDamage");
    }
}
```

### IK solver cost (high)

Symptoms: frame rate drops with many characters, animation update dominates the profiler, IK quality varies with frame rate.

Cause: each chain needs several iterations per frame; full-body IK can cost 10x FK and runs on the main thread.

```
IK Budget Guidelines (per character):
- Foot IK: 2 chains, 3 iterations each (~0.1ms)
- Hand IK: 2 chains, 3 iterations (~0.1ms)
- Look At: 1 chain, single pass (~0.02ms)
- Full Body: AVOID or LOD aggressively (~1-2ms)

LOD Strategy:
- Distance 0-10m: Full IK
- Distance 10-25m: Foot IK only
- Distance 25m+: No IK, baked animation

Optimization:
1. Reduce iteration count (3 is usually enough)
2. Skip IK when not visible
3. Update IK at reduced frequency (every 2-3 frames)
4. Use analytical IK for 2-bone chains
```

### Additive reference pose mismatch (critical)

Symptoms: character explodes when an additive plays, bones rotate to impossible angles, a subtle additive becomes extreme.

Cause: Additive = TargetPose - ReferencePose; a reference pose that doesn't match the base makes the delta wrong and it compounds.

Solution:
1. Use a consistent reference pose (usually T-pose or first frame)
2. Build the additive from the same base (Walking + Tired additive: reference is Walking frame 1)
3. Test on every intended base
4. Clamp bone rotations

### Animation events skipped at low frame rates (medium)

Symptoms: footsteps silent at low FPS, damage frame never fires, VFX at the wrong time.

Cause: events fire when animation time crosses the event time; a large delta can jump over it.

Solution: use event windows instead of single frames, or check a normalized-time window in code.

```csharp
public class SafeAnimationEvents : StateMachineBehaviour
{
    public float damageWindowStart = 0.3f;
    public float damageWindowEnd = 0.5f;
    private bool damageDealt = false;

    public override void OnStateUpdate(Animator animator,
        AnimatorStateInfo stateInfo, int layerIndex)
    {
        float normalizedTime = stateInfo.normalizedTime % 1f;

        if (!damageDealt &&
            normalizedTime >= damageWindowStart &&
            normalizedTime <= damageWindowEnd)
        {
            // Deal damage
            damageDealt = true;
        }
    }

    public override void OnStateExit(Animator animator,
        AnimatorStateInfo stateInfo, int layerIndex)
    {
        damageDealt = false;
    }
}
```

### Retargeting scale problems (medium)

Symptoms: hands don't reach targets, feet float or clip, clips look stretched, IK targets are off.

Cause: humanoid retargeting normalizes motion but can't account for every proportion difference.

Solution:
1. Design characters with similar proportions
2. Use IK for contacts (hands on objects, feet on ground)
3. Per-character bone scale offsets
4. Motion warping to adjust root motion for scale

### Layer weight popping (medium)

Symptoms: upper body snaps when aiming, visible pop when a layer turns on.

Cause: setting a layer weight from 0 to 1 in one frame.

```csharp
public class LayerWeightController : MonoBehaviour
{
    private Animator animator;
    private float targetWeight;
    private float currentWeight;
    private int layerIndex = 1;

    [SerializeField] private float blendSpeed = 5f;

    void Update()
    {
        // Smoothly interpolate layer weight
        currentWeight = Mathf.MoveTowards(currentWeight, targetWeight,
            blendSpeed * Time.deltaTime);
        animator.SetLayerWeight(layerIndex, currentWeight);
    }

    public void EnableLayer() { targetWeight = 1f; }
    public void DisableLayer() { targetWeight = 0f; }
}
```

### Motion matching memory (high)

Cause: every mocap frame becomes a searchable pose (30 min at 30 fps = 54,000 poses).

```
Memory Optimization:
1. Reduce pose database resolution (15fps vs 30fps)
2. Compress pose data (quantize, delta encoding)
3. Cluster similar poses, store representatives
4. Stream pose data (load chunks as needed)
5. Share databases between similar characters

Typical budgets:
- Main character: 50-100MB pose database
- NPCs: 10-20MB shared database
- Crowds: 2-5MB minimal database
```
using UnityEngine;
using UnityEngine.InputSystem;

public class PlayerController : MonoBehaviour
{
    Animator animator;
    PlayerInput input;

    void Update()
    {
        animator.SetFloat("Speed", 1f);
        animator.SetBool("IsGrounded", true);
        if (input.actions["Jump"].WasPressedThisFrame())
            animator.SetTrigger("Jump");
    }

    void OnTriggerEnter(Collider other)
    {
        if (other.CompareTag("Pickup")) { }
    }
}

using UnityEngine;

public class EnemyHit : MonoBehaviour
{
    Animator animator;
    Material mat;
    int combo;

    void OnTriggerEnter(Collider other)
    {
        if (other.CompareTag("Enemey"))            // planted: typo, should be Enemy
        {
            animator.SetTrigger("Hut");            // planted: Hit or Hurt? no single answer
            animator.SetTrigger("Attack" + combo); // planted: built at runtime
            mat.SetFloat("_RimPowr", 4f);          // planted: typo, should be _RimPower
            Debug.Log("Enemey hit");               // not a reference: must not be flagged
        }
        if (other.CompareTag("Player")) { }        // built-in tag: must not be flagged
    }
}

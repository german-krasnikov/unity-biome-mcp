using UnityEngine;

public sealed class DemoSpinner : MonoBehaviour
{
    private void Update()
    {
        transform.Rotate(0f, 90f * Time.deltaTime, 0f);
    }
}

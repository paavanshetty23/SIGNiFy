using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Networking;

[System.Serializable]
public class GlossEntry
{
    public string gloss;

    public float start;

    public float end;
}

[System.Serializable]
public class GlossList
{
    public List<GlossEntry> items;
}

public class GlossAnimationPlayer : MonoBehaviour
{
    public Animator animator;

    [Header("Animation")]

    public float transitionTime = 0.22f;

    public float speedMultiplier = 1.0f;

    List<GlossEntry> timeline =
        new List<GlossEntry>();

    int currentIndex = 0;

    float timer = 0f;

    bool timelineLoaded = false;

    void Start()
    {
        StartCoroutine(
            LoadGloss()
        );
    }

    IEnumerator LoadGloss()
    {
        UnityWebRequest request =
            UnityWebRequest.Get(
                "http://127.0.0.1:5000/gloss"
            );

        yield return request.SendWebRequest();

        if (
            request.result ==
            UnityWebRequest.Result.Success
        )
        {
            string json =
                request.downloadHandler.text;

            json =
                "{\"items\":"
                + json
                + "}";

            GlossList wrapper =
                JsonUtility.FromJson
                <GlossList>(json);

            timeline =
                wrapper.items;

            timelineLoaded = true;

            Debug.Log(
                "Gloss timeline loaded: "
                + timeline.Count
            );
        }
        else
        {
            Debug.LogError(
                request.error
            );
        }
    }

    void Update()
    {
        if (
            !timelineLoaded
            || timeline.Count == 0
        )
        {
            return;
        }

        timer +=
            Time.deltaTime *
            speedMultiplier;

        if (
            currentIndex >=
            timeline.Count
        )
        {
            return;
        }

        GlossEntry current =
            timeline[currentIndex];

        if (
            timer >= current.start
        )
        {
            PlayGloss(
                current
            );

            currentIndex++;
        }
    }

    void PlayGloss(
        GlossEntry entry
    )
    {
        string clipName =
            entry.gloss
            .Trim()
            .ToLower();

        int stateHash =
            Animator.StringToHash(
                clipName
            );

        if (
            animator.HasState(
                0,
                stateHash
            )
        )
        {
            float duration =
                entry.end -
                entry.start;

            animator.speed =
                Mathf.Clamp(
                    1f / Mathf.Max(
                        duration,
                        0.5f
                    ),
                    0.8f,
                    1.5f
                );

            animator.CrossFade(
                stateHash,
                transitionTime
            );

            Debug.Log(
                "Playing: "
                + clipName
            );
        }
        else
        {
            Debug.LogWarning(
                "Animation missing: "
                + clipName
            );
        }
    }
}
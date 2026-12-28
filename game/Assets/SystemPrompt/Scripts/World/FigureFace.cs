using System.Collections.Generic;
using UnityEngine;

namespace SystemPrompt.World
{
    // 脸：表情、眨眼、说话的嘴、眼珠。形态键的名字见 art/characters/kit/face.py 的 EXPR。
    sealed class FigureFace
    {
        const float BlinkTime = 0.14f;
        static readonly string[] Vowels = { "A", "I", "U", "E", "O" };
        static readonly string[] Mouths = { "Smile", "Frown", "Grin", "Pout", "Ajar", "Surprised", "O", "A", "I" };

        readonly SkinnedMeshRenderer skin;
        readonly PersonData data;
        readonly int blink, squint, lookLeft, lookRight, lookUp, lookDown;
        readonly int[] vowels;
        readonly float[] want, now, sent;
        readonly bool[] mouth;
        readonly System.Random random;
        string expression = "neutral";
        string asked, mood;                                      // 对话、剧情要的；动作自己带的。没有是 null
        int askedAt, moodSince;                                  // 第几次吩咐的时候要的；那段动作是第几次吩咐
        float closed;                                            // 这个表情本来就闭着多少眼
        float blinkIn, blinkAt = -1f;
        bool again;
        int vowel;
        float vowelLeft, vowelOpen, open;

        public bool Talking;

        public FigureFace(SkinnedMeshRenderer skin, PersonData data, int seed)
        {
            this.skin = skin;
            this.data = data;
            random = new System.Random(seed);
            var mesh = skin.sharedMesh;
            var count = mesh.blendShapeCount;
            want = new float[count];
            now = new float[count];
            sent = new float[count];
            mouth = new bool[count];
            int At(string name) => mesh.GetBlendShapeIndex(name);
            blink = At("Blink");
            squint = At("BlinkSmile");
            lookLeft = At("LookLeft");
            lookRight = At("LookRight");
            lookUp = At("LookUp");
            lookDown = At("LookDown");
            vowels = System.Array.ConvertAll(Vowels, At);
            foreach (var name in Mouths)
                if (At(name) >= 0) mouth[At(name)] = true;
            if (blink < 0) Debug.LogError($"人物 {data.look} 的脸没有形态键 Blink，不会眨眼");
            blinkIn = 1f + Chance() * 4f;
        }

        float Chance() => (float)random.NextDouble();

        // 要一个表情，neutral 是要一张平静的脸，null 是没有要求。now：这个人到现在动作吩咐过几次（FigureMotor.Asked）。
        public void Set(string name, int now)
        {
            (asked, askedAt) = (string.IsNullOrEmpty(name) ? null : name, now);
            Choose();
        }

        // 动作自己带着的表情：趴着睡闭着眼，叹气垮着脸。放完了换回要过的那个。
        public void Follow((string Name, int Since) with)
        {
            if (with.Name == mood && with.Since == moodSince) return;
            (mood, moodSince) = with;
            Choose();
        }

        // 后来的算数：动作开始以后又点名要的，盖过动作带的。
        void Choose() => Wear(mood != null && (asked == null || askedAt < moodSince) ? mood : asked ?? "neutral");

        // 不认识的表情报错，脸不变。
        void Wear(string name)
        {
            if (name == expression) return;
            var face = data.faces == null ? null : System.Array.Find(data.faces, f => f.name == name);
            if (face == null)
            {
                if (name != "neutral") Debug.LogError($"人物 {data.look} 没有表情 {name}");
                else System.Array.Clear(want, 0, want.Length);
                return;
            }
            expression = name;
            System.Array.Clear(want, 0, want.Length);
            for (var i = 0; i < (face.keys?.Length ?? 0); i++)
            {
                var k = skin.sharedMesh.GetBlendShapeIndex(face.keys[i]);
                if (k >= 0) want[k] = Mathf.Clamp01(face.weights[i]);
            }
            closed = Mathf.Max(blink >= 0 ? want[blink] : 0f, squint >= 0 ? want[squint] : 0f);
        }

        // eyes：眼珠往右、往上转多少度。
        public void Step(float dt, Vector2 eyes)
        {
            var ease = 1f - Mathf.Exp(-dt / 0.07f);
            var shut = Blink(dt);
            Speak(dt);
            for (var i = 0; i < want.Length; i++)
            {
                var goal = want[i];
                if (open > 0f && mouth[i]) goal *= 1f - open * 0.55f;
                now[i] = Mathf.Lerp(now[i], goal, ease);
            }
            for (var i = 0; i < want.Length; i++)
            {
                var v = now[i];
                if (i == blink) v = Mathf.Max(v, shut * (1f - closed));
                for (var k = 0; k < vowels.Length; k++)
                    if (vowels[k] == i) v = Mathf.Max(v, k == vowel ? open * vowelOpen : 0f);
                if (i == lookRight) v = Mathf.Clamp01(eyes.x / 16f);
                else if (i == lookLeft) v = Mathf.Clamp01(-eyes.x / 16f);
                else if (i == lookUp) v = Mathf.Clamp01(eyes.y / 10f);
                else if (i == lookDown) v = Mathf.Clamp01(-eyes.y / 10f);
                if (Mathf.Abs(v - sent[i]) < 0.004f && !(v == 0f && sent[i] != 0f)) continue;
                sent[i] = v;
                skin.SetBlendShapeWeight(i, v * 100f);
            }
        }

        // 隔两秒到五秒半眨一次，五次里有一次连眨两下。
        float Blink(float dt)
        {
            blinkIn -= dt;
            if (blinkAt < 0f)
            {
                if (blinkIn > 0f) return 0f;
                blinkAt = 0f;
            }
            blinkAt += dt;
            var t = blinkAt / BlinkTime;
            if (t < 1f) return Mathf.Clamp01(Mathf.Sin(t * Mathf.PI) * 1.4f);
            blinkAt = -1f;
            again = !again && Chance() < 0.2f;
            blinkIn = again ? 0.12f : 2f + Chance() * 3.5f;
            return 0f;
        }

        // 没有逐字的口型，按说话的快慢换元音，中间偶尔合一下。
        void Speak(float dt)
        {
            open = Mathf.MoveTowards(open, Talking ? 1f : 0f, dt / 0.09f);
            if (open <= 0f) return;
            vowelLeft -= dt;
            if (vowelLeft <= 0f)
            {
                vowelLeft = 0.075f + Chance() * 0.08f;
                vowel = Chance() < 0.18f ? -1 : (vowel + 1 + (int)(Chance() * 4f)) % Vowels.Length;
                vowelGoal = 0.4f + Chance() * 0.5f;
            }
            vowelOpen = Mathf.Lerp(vowelOpen, vowel < 0 ? 0f : vowelGoal, 1f - Mathf.Exp(-dt / 0.028f));
        }

        float vowelGoal;
    }
}

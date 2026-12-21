// forjia's bot bridge for Unity (Input System package). Installed by `forjia play bridge
// --engine unity` into Assets/ForjiaBot/. Compiled only into development builds and the
// editor, so a release build never contains it.
//
// Start the player with:  -forjiaBot HOST:PORT:TOKEN -forjiaStart SceneName
// The game exposes what the bot may read with one MonoBehaviour implementing IForjiaBotHooks.
// Controls are Input System Key names ("A", "D", "W", "S", "E", "Space"): the bridge queues
// keyboard state events, so the game's own bindings and actions see real key presses.
#if DEVELOPMENT_BUILD || UNITY_EDITOR
using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Net.Sockets;
using System.Text;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;

namespace Forjia.Bot
{
    public interface IForjiaBotHooks
    {
        // Flat keys: "player.position" (Vector2/Vector3), "level.complete", "player.dead",
        // "dialogue.open", "game.state", "room.id", "debug.cheats", ...
        Dictionary<string, object> ForjiaState();
        // Target id ("npc:keeper", "exit:door") -> world position.
        Dictionary<string, Vector3> ForjiaTargets();
        // Events since the last call, in the bot-run log format ("event" plus fields).
        List<Dictionary<string, object>> ForjiaEvents();
    }

    public sealed class ForjiaBotBridge : MonoBehaviour
    {
        const int ReadTimeoutMs = 60000;
        // The sound the player hears: every 50 ms of real time, the peak of the listener's
        // output; at or above 0.01 of full scale is audible, and audible samples less than
        // 0.5 s apart form one stretch. Sent on every reply as "audio".
        const float AudioSampleS = 0.05f, AudiblePeak = 0.01f, AudioGapS = 0.5f;
        readonly float[] audioBuffer = new float[1024];
        float audioNext, audioStart = -1f, audioLast = -1f, peak, maxPeak, audibleS, longestS;
        TcpClient client;
        NetworkStream stream;
        readonly StringBuilder pending = new StringBuilder();
        readonly HashSet<Key> held = new HashSet<Key>();
        Keyboard keyboard;
        int framesLeft;
        long tick;
        string capture;
        bool waiting;
        long frames;
        int fps = 60;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot()
        {
            var address = Argument("-forjiaBot");
            if (address == null) return;
            var go = new GameObject("ForjiaBotBridge");
            DontDestroyOnLoad(go);
            go.AddComponent<ForjiaBotBridge>().Connect(address, Argument("-forjiaStart"));
        }

        static string Argument(string name)
        {
            var args = Environment.GetCommandLineArgs();
            for (int i = 0; i < args.Length - 1; i++)
                if (args[i] == name) return args[i + 1];
            return null;
        }

        void Connect(string address, string start)
        {
            var parts = address.Split(':');
            if (parts.Length != 3) { Fail("expected HOST:PORT:TOKEN"); return; }
            fps = Application.targetFrameRate > 0 ? Application.targetFrameRate : 60;
            Time.captureDeltaTime = 1f / fps;  // fixed steps: game time does not follow the clock
            keyboard = Keyboard.current ?? InputSystem.AddDevice<Keyboard>();
            if (!string.IsNullOrEmpty(start)) SceneManager.LoadScene(start);
            client = new TcpClient();
            client.Connect(parts[0], int.Parse(parts[1], CultureInfo.InvariantCulture));
            stream = client.GetStream();
            stream.ReadTimeout = ReadTimeoutMs;
            Send("{\"hello\":" + Json.Quote(parts[2]) + ",\"engine\":\"unity\",\"version\":"
                 + Json.Quote(Application.unityVersion) + ",\"fps\":" + fps
                 + ",\"actions\":[],\"capture\":" + (SystemInfo.graphicsDeviceType
                 != UnityEngine.Rendering.GraphicsDeviceType.Null ? "true" : "false") + "}");
            NextCommand();
        }

        void Update()
        {
            if (stream == null || waiting) return;
            Listen();
            frames++;
            ApplyKeys();  // re-queue every frame so held keys stay held
            if (--framesLeft > 0) return;
            waiting = true;
            StartCoroutine(ReplyAtEndOfFrame());
        }

        void Listen()
        {
            var now = Time.realtimeSinceStartup;
            if (now < audioNext) return;
            audioNext = now + AudioSampleS;
            peak = 0f;
            for (int channel = 0; channel < 2; channel++)
            {
                AudioListener.GetOutputData(audioBuffer, channel);
                foreach (var sample in audioBuffer) peak = Mathf.Max(peak, Mathf.Abs(sample));
            }
            maxPeak = Mathf.Max(maxPeak, peak);
            if (peak < AudiblePeak) return;
            if (audioLast < 0f || now - audioLast > AudioGapS) audioStart = now;
            audioLast = now;
            audibleS += AudioSampleS;
            longestS = Mathf.Max(longestS, audioLast - audioStart + AudioSampleS);
        }

        string AudioJson()
        {
            return "{\"measured\":true,\"peak\":" + Json.Number(peak) + ",\"max_peak\":"
                   + Json.Number(maxPeak) + ",\"audible_s\":" + Json.Number(audibleS)
                   + ",\"longest_s\":" + Json.Number(longestS) + ",\"sources\":1,\"wall\":"
                   + Json.Number(Time.realtimeSinceStartup) + "}";
        }

        IEnumerator ReplyAtEndOfFrame()
        {
            yield return new WaitForEndOfFrame();
            string captured = "null";
            if (!string.IsNullOrEmpty(capture))
            {
                var texture = ScreenCapture.CaptureScreenshotAsTexture();
                File.WriteAllBytes(capture, texture.EncodeToPNG());
                Destroy(texture);
                captured = Json.Quote(capture);
            }
            IForjiaBotHooks hooks = null;
            foreach (var behaviour in FindObjectsByType<MonoBehaviour>(FindObjectsSortMode.None))
                if (behaviour is IForjiaBotHooks found) { hooks = found; break; }
            var state = hooks != null ? Json.Write(hooks.ForjiaState()) : "{}";
            var targets = "{}";
            if (hooks != null)
            {
                var map = new Dictionary<string, object>();
                foreach (var pair in hooks.ForjiaTargets()) map[pair.Key] = pair.Value;
                targets = Json.Write(map);
            }
            var events = hooks != null ? Json.Write(hooks.ForjiaEvents()) : "[]";
            Send("{\"tick\":" + tick + ",\"t\":" + Json.Number((double)frames / fps)
                 + ",\"state\":" + state + ",\"targets\":" + targets + ",\"events\":" + events
                 + ",\"captured\":" + captured + ",\"audio\":" + AudioJson() + "}");
            waiting = false;
            NextCommand();
        }

        void NextCommand()
        {
            string line;
            try { line = ReadLine(); }
            catch (Exception error) { Fail("forjia went away: " + error.Message); return; }
            if (line == null) { Fail("forjia went away"); return; }
            var command = Json.Parse(line) as Dictionary<string, object>;
            if (command == null) { Fail("forjia sent a line that is not a JSON object"); return; }
            if (command.TryGetValue("quit", out var quit) && quit is bool q && q)
            {
                held.Clear();
                ApplyKeys();
                Application.Quit(0);
                stream = null;
                return;
            }
            tick = Convert.ToInt64(command["tick"], CultureInfo.InvariantCulture);
            framesLeft = Math.Max(1, Convert.ToInt32(command["frames"], CultureInfo.InvariantCulture));
            capture = command.TryGetValue("capture", out var c) ? c as string : null;
            held.Clear();
            if (command.TryGetValue("hold", out var hold) && hold is Dictionary<string, object> keys)
                foreach (var name in keys.Keys)
                    if (Enum.TryParse(name, true, out Key key)) held.Add(key);
                    else Debug.LogError("forjia bot bridge: unknown Key '" + name + "'");
            ApplyKeys();
        }

        void ApplyKeys()
        {
            var keys = new Key[held.Count];
            held.CopyTo(keys);
            InputSystem.QueueStateEvent(keyboard, new KeyboardState(keys));
        }

        string ReadLine()
        {
            var buffer = new byte[4096];
            for (;;)
            {
                var text = pending.ToString();
                var index = text.IndexOf('\n');
                if (index >= 0)
                {
                    pending.Remove(0, index + 1);
                    return text.Substring(0, index);
                }
                var count = stream.Read(buffer, 0, buffer.Length);
                if (count <= 0) return null;
                pending.Append(Encoding.UTF8.GetString(buffer, 0, count));
            }
        }

        void Send(string line)
        {
            var bytes = Encoding.UTF8.GetBytes(line + "\n");
            stream.Write(bytes, 0, bytes.Length);
        }

        void Fail(string message)
        {
            Debug.LogError("forjia bot bridge: " + message);
            stream = null;
            Application.Quit(1);
        }
    }

    // The small JSON subset the protocol needs: objects, arrays, strings, numbers, booleans.
    static class Json
    {
        public static string Quote(string s)
        {
            var sb = new StringBuilder("\"");
            foreach (var ch in s)
            {
                if (ch == '"' || ch == '\\') sb.Append('\\').Append(ch);
                else if (ch < ' ') sb.Append("\\u").Append(((int)ch).ToString("x4"));
                else sb.Append(ch);
            }
            return sb.Append('"').ToString();
        }

        public static string Number(double d) => d.ToString("R", CultureInfo.InvariantCulture);

        public static string Write(object value)
        {
            switch (value)
            {
                case null: return "null";
                case bool b: return b ? "true" : "false";
                case string s: return Quote(s);
                case Vector2 v: return "[" + Number(v.x) + "," + Number(v.y) + "]";
                case Vector3 v: return "[" + Number(v.x) + "," + Number(v.y) + "," + Number(v.z) + "]";
                case int or long or float or double:
                    return Number(Convert.ToDouble(value, CultureInfo.InvariantCulture));
                case IDictionary<string, object> map:
                    var parts = new List<string>();
                    foreach (var pair in map) parts.Add(Quote(pair.Key) + ":" + Write(pair.Value));
                    return "{" + string.Join(",", parts) + "}";
                case IEnumerable list:
                    var items = new List<string>();
                    foreach (var item in list) items.Add(Write(item));
                    return "[" + string.Join(",", items) + "]";
                default: return Quote(value.ToString());
            }
        }

        public static object Parse(string text)
        {
            int i = 0;
            try { return Value(text, ref i); } catch { return null; }
        }

        static void Skip(string t, ref int i) { while (i < t.Length && char.IsWhiteSpace(t[i])) i++; }

        static object Value(string t, ref int i)
        {
            Skip(t, ref i);
            var ch = t[i];
            if (ch == '{')
            {
                var map = new Dictionary<string, object>();
                i++; Skip(t, ref i);
                if (t[i] == '}') { i++; return map; }
                for (;;)
                {
                    var key = (string)Value(t, ref i);
                    Skip(t, ref i); i++;  // ':'
                    map[key] = Value(t, ref i);
                    Skip(t, ref i);
                    if (t[i++] == '}') return map;
                }
            }
            if (ch == '[')
            {
                var list = new List<object>();
                i++; Skip(t, ref i);
                if (t[i] == ']') { i++; return list; }
                for (;;)
                {
                    list.Add(Value(t, ref i));
                    Skip(t, ref i);
                    if (t[i++] == ']') return list;
                }
            }
            if (ch == '"')
            {
                var sb = new StringBuilder();
                i++;
                while (t[i] != '"')
                {
                    if (t[i] == '\\')
                    {
                        i++;
                        if (t[i] == 'u') { sb.Append((char)Convert.ToInt32(t.Substring(i + 1, 4), 16)); i += 5; continue; }
                        sb.Append(t[i] == 'n' ? '\n' : t[i] == 't' ? '\t' : t[i]);
                        i++;
                        continue;
                    }
                    sb.Append(t[i++]);
                }
                i++;
                return sb.ToString();
            }
            if (t.Substring(i).StartsWith("true")) { i += 4; return true; }
            if (t.Substring(i).StartsWith("false")) { i += 5; return false; }
            if (t.Substring(i).StartsWith("null")) { i += 4; return null; }
            int start = i;
            while (i < t.Length && "+-0123456789.eE".IndexOf(t[i]) >= 0) i++;
            return double.Parse(t.Substring(start, i - start), CultureInfo.InvariantCulture);
        }
    }
}
#endif

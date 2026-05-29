#ifndef PROCESSOR_H_
#define PROCESSOR_H_

#ifdef WIN32
    #include <windows.h>

    #define _HAS_STD_BYTE 0
    #define AIUI_SLEEP Sleep
#else
    #include <unistd.h>

    #define AIUI_SLEEP(x) usleep(x * 1000)
#endif

#undef AIUI_LIB_COMPILING

#include <cstring>
#include <fstream>
#include <iostream>
#include <cstdio> 
#include <sys/stat.h> 

#include "aiui/AIUI_V2.h"
#include "aiui/PcmPlayer_C.h"
#include "json/json.h"
#include "../src/utils/StreamNlpTtsHelper.h"
#include "../src/utils/IatResultUtil.h"
#include "../src/utils/Base64Util.h"
#include "AudioListenThread.h"
#include "PCMPlayer.h"
#include <ollama_chat_ros/Chat.h>

#include "ros/ros.h"
#include "std_msgs/String.h"
#include "std_msgs/Int8.h"
#include <signal.h>

#define AIUI_V2

// 是否使用语义后合成。当在AIUI平台应用配置页面打开"语音合成"开关时，需要打开该宏
//#define USE_POST_SEMANTIC_TTS

using namespace std;
using namespace aiui_va;
using namespace aiui_v2;

//#define CURRENT_PATH "/home/wheeltec/wheeltec_robot/src/wheeltec_aiui_ros"

IAIUIAgent* g_pAgent = nullptr;

std::mutex threadMutex;
std::unique_ptr<AudioListenThread> audioListeningThread;
std::unique_ptr<PCMPlayer> player;

#define TEST_ROOT_DIR       "/AIUI/"
#
#ifdef TURING_UNIT_SUPPORT
    #define CFG_FILE    "/AIUI/cfg/turing.cfg"
#else
    #define CFG_FILE    "/AIUI/cfg/aiui.cfg"
#endif
#
#define TEST_AUDIO      "/AIUI/audio/test.pcm"
#define LOG_DIR         "/AIUI/msc/aiui.log"
#define MSC_DIR         "/AIUI/msc/"
#define TEST_TTS        "/AIUI/text/tts.txt"
#define TEST_SEE_SAY    "/AIUI/text/see_say.txt"

//PATH
string TEST_ROOT_DIR_PATH;
string CFG_FILE_PATH;
string TEST_AUDIO_PATH;
string LOG_DIR_PATH;
string MSC_DIR_PATH;
string TEST_TTS_PATH;
string TEST_SEE_SAY_PATH;

#define SEND_AIUIMESSAGE(cmd, arg1, arg2, params, data)                               \
    do {                                                                         \
        if (!g_pAgent) break;                                                       \
        IAIUIMessage* msg = IAIUIMessage::create(cmd, arg1, arg2, params, data); \
        g_pAgent->sendMessage(msg);                                                 \
        msg->destroy();                                                          \
    } while (false)

#define SEND_AIUIMESSAGE4(cmd, arg1, arg2, params) SEND_AIUIMESSAGE(cmd, arg1, arg2, params, nullptr)
#define SEND_AIUIMESSAGE3(cmd, arg1, arg2)              SEND_AIUIMESSAGE4(cmd, arg1, arg2, "")
#define SEND_AIUIMESSAGE2(cmd, arg1)                         SEND_AIUIMESSAGE3(cmd, arg1, 0)
#define SEND_AIUIMESSAGE1(cmd)                                    SEND_AIUIMESSAGE2(cmd, 0)

class DemoListener : public IAIUIListener
{
private:
    class TtsHelperListener : public StreamNlpTtsHelper::Listener{
        public:
            void onText(const StreamNlpTtsHelper::OutTextSeg& textSeg) override;
            void onFinish(const string& fullText) override;
            void onTtsData(const Json::Value& bizParamJson, const char* audio, int len) override;
    };

private:
    std::shared_ptr<StreamNlpTtsHelper> m_pTtsHelper;

public:
    DemoListener();
    ~DemoListener();
    void onEvent(const IAIUIEvent& event) override;
    bool mMoreDetails = true;

private:
    fstream mFs;

    // 当前合成sid
    string mCurTtsSid;

    // 当前识别sid
    string mCurIatSid;

    // 识别结果缓存
    string mIatTextBuffer;

    // 流式nlp的应答语缓存
    string mStreamNlpAnswerBuffer;

    // 意图的数量
    int mIntentCnt = 0;

private:
    static void processIntentJson(Json::Value& params, Json::Value& intentJson, std::string& resultStr, 
                                int eosRsltTime,std::string& sid);
    void handleEvent(const IAIUIEvent& event);

};

DemoListener* g_pListener = nullptr;

class  AIUI_Node {
public:
    AIUI_Node();
    ~AIUI_Node();
    void sendMessage(const std::string& message);

private:
    string tts_text;
    int awake_flag = 0;                         //唤醒标志位
    bool is_wakeup_called = false;
    bool waiting_for_response_ = false;
    //ros::Publisher chat_words_pub;
    //ros::Subscriber tts_words_sub;
    ros::Subscriber awake_flag_sub;
    ros::ServiceClient chat_client;

    //void tts_Callback(const std_msgs::String& msg);
    void awake_Callback(const std_msgs::Int8 msg);
    string removeTags(const std::string& input);
};
std::shared_ptr<AIUI_Node> node;

#endif /* PROCESSOR_H_ */
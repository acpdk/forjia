// forjia's bot bridge for Unreal Engine 5: see ForjiaBotBridge.h.
#include "ForjiaBotBridge.h"

#if !UE_BUILD_SHIPPING
#include "Dom/JsonObject.h"
#include "EngineUtils.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformTime.h"
#include "InputAction.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Sockets.h"
#include "SocketSubsystem.h"
#include "UnrealClient.h"
#endif

static const double ReadTimeoutSeconds = 60.0;

bool UForjiaBotBridge::ShouldCreateSubsystem(UObject* Outer) const
{
#if UE_BUILD_SHIPPING
	return false;
#else
	FString Address;
	return FParse::Value(FCommandLine::Get(), TEXT("ForjiaBot="), Address);
#endif
}

void UForjiaBotBridge::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
#if !UE_BUILD_SHIPPING
	FString Address;
	FParse::Value(FCommandLine::Get(), TEXT("ForjiaBot="), Address);
	FParse::Value(FCommandLine::Get(), TEXT("FPS="), Fps);
	Fps = FMath::Max(Fps, 1);
	if (!Connect(Address))
	{
		Fail(TEXT("cannot connect to forjia"));
	}
#endif
}

void UForjiaBotBridge::Deinitialize()
{
#if !UE_BUILD_SHIPPING
	if (Socket)
	{
		Socket->Close();
		ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM)->DestroySocket(Socket);
		Socket = nullptr;
	}
#endif
	Super::Deinitialize();
}

TStatId UForjiaBotBridge::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UForjiaBotBridge, STATGROUP_Tickables);
}

#if !UE_BUILD_SHIPPING
bool UForjiaBotBridge::Connect(const FString& Address)
{
	TArray<FString> Parts;
	Address.ParseIntoArray(Parts, TEXT(":"));
	if (Parts.Num() != 3)
	{
		return false;
	}
	ISocketSubsystem* Sockets = ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM);
	TSharedRef<FInternetAddr> Addr = Sockets->CreateInternetAddr();
	bool bValid = false;
	Addr->SetIp(*Parts[0], bValid);
	Addr->SetPort(FCString::Atoi(*Parts[1]));
	if (!bValid)
	{
		return false;
	}
	Socket = Sockets->CreateSocket(NAME_Stream, TEXT("ForjiaBot"), false);
	if (!Socket || !Socket->Connect(*Addr))
	{
		return false;
	}
	Send(FString::Printf(TEXT("{\"hello\":\"%s\",\"engine\":\"unreal\",\"version\":\"%s\",\"fps\":%d,"
		"\"actions\":[],\"capture\":%s}"), *Parts[2], *FEngineVersion::Current().ToString(), Fps,
		FApp::CanEverRender() ? TEXT("true") : TEXT("false")));
	return NextCommand();
}

void UForjiaBotBridge::Tick(float DeltaTime)
{
	if (!Socket)
	{
		return;
	}
	++Frames;
	Inject();
	if (--FramesLeft > 0)
	{
		return;
	}
	Reply();
	if (!NextCommand())
	{
		Fail(TEXT("forjia went away"));
	}
}

void UForjiaBotBridge::Inject()
{
	UWorld* World = GetGameInstance() ? GetGameInstance()->GetWorld() : nullptr;
	APlayerController* Controller = World ? World->GetFirstPlayerController() : nullptr;
	ULocalPlayer* Player = Controller ? Controller->GetLocalPlayer() : nullptr;
	UEnhancedInputLocalPlayerSubsystem* Input = Player ? Player->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>() : nullptr;
	if (!Input)
	{
		return;
	}
	// Injected input lasts one frame, so held actions are injected every frame.
	for (const TPair<FString, float>& Pair : Held)
	{
		if (const UInputAction* Action = LoadObject<UInputAction>(nullptr, *Pair.Key))
		{
			Input->InjectInputForAction(Action, FInputActionValue(Pair.Value > 0.f), {}, {});
		}
	}
	for (const TPair<FString, FVector2D>& Pair : Axes)
	{
		if (const UInputAction* Action = LoadObject<UInputAction>(nullptr, *Pair.Key))
		{
			Input->InjectInputForAction(Action, FInputActionValue(Pair.Value), {}, {});
		}
	}
}

static FString HookJson(UObject* Hooks, int32 Which, const TCHAR* Empty)
{
	if (!Hooks)
	{
		return Empty;
	}
	FString Text = Which == 0 ? IForjiaBotHooks::Execute_GetForjiaState(Hooks)
		: Which == 1 ? IForjiaBotHooks::Execute_GetForjiaTargets(Hooks)
		: IForjiaBotHooks::Execute_GetForjiaEvents(Hooks);
	return Text.IsEmpty() ? FString(Empty) : Text;
}

void UForjiaBotBridge::Reply()
{
	UObject* Hooks = nullptr;
	if (UWorld* World = GetGameInstance() ? GetGameInstance()->GetWorld() : nullptr)
	{
		for (TActorIterator<AActor> It(World); It; ++It)
		{
			if (It->GetClass()->ImplementsInterface(UForjiaBotHooks::StaticClass()))
			{
				Hooks = *It;
				break;
			}
		}
	}
	FString Captured = TEXT("null");
	if (!CapturePath.IsEmpty() && FApp::CanEverRender())
	{
		// The screenshot is written at the end of the next rendered frame.
		FScreenshotRequest::RequestScreenshot(CapturePath, false, false);
		Captured = FString::Printf(TEXT("\"%s\""), *CapturePath.ReplaceCharWithEscapedChar());
	}
	Send(FString::Printf(TEXT("{\"tick\":%lld,\"t\":%f,\"state\":%s,\"targets\":%s,\"events\":%s,\"captured\":%s}"),
		TickNumber, double(Frames) / Fps, *HookJson(Hooks, 0, TEXT("{}")), *HookJson(Hooks, 1, TEXT("{}")),
		*HookJson(Hooks, 2, TEXT("[]")), *Captured));
}

bool UForjiaBotBridge::NextCommand()
{
	FString Line;
	if (!ReadLine(Line))
	{
		return false;
	}
	TSharedPtr<FJsonObject> Command;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Line), Command) || !Command.IsValid())
	{
		return false;
	}
	bool bQuit = false;
	if (Command->TryGetBoolField(TEXT("quit"), bQuit) && bQuit)
	{
		Held.Empty();
		Axes.Empty();
		FPlatformMisc::RequestExit(false);
		Socket->Close();
		Socket = nullptr;
		return true;
	}
	TickNumber = static_cast<int64>(Command->GetNumberField(TEXT("tick")));
	FramesLeft = FMath::Max(1, static_cast<int32>(Command->GetNumberField(TEXT("frames"))));
	CapturePath.Empty();
	Command->TryGetStringField(TEXT("capture"), CapturePath);
	Held.Empty();
	Axes.Empty();
	const TSharedPtr<FJsonObject>* Hold = nullptr;
	if (Command->TryGetObjectField(TEXT("hold"), Hold))
	{
		for (const auto& Pair : (*Hold)->Values)
		{
			Held.Add(Pair.Key, static_cast<float>(Pair.Value->AsNumber()));
		}
	}
	const TSharedPtr<FJsonObject>* AxisValues = nullptr;
	if (Command->TryGetObjectField(TEXT("axes"), AxisValues))
	{
		for (const auto& Pair : (*AxisValues)->Values)
		{
			const TArray<TSharedPtr<FJsonValue>>& Values = Pair.Value->AsArray();
			if (Values.Num() == 2)
			{
				Axes.Add(Pair.Key, FVector2D(Values[0]->AsNumber(), Values[1]->AsNumber()));
			}
		}
	}
	return true;
}

bool UForjiaBotBridge::ReadLine(FString& Line)
{
	const double Deadline = FPlatformTime::Seconds() + ReadTimeoutSeconds;
	while (FPlatformTime::Seconds() < Deadline)
	{
		const int32 Newline = Pending.Find('\n');
		if (Newline != INDEX_NONE)
		{
			Line = FString(FUTF8ToTCHAR(reinterpret_cast<const ANSICHAR*>(Pending.GetData()), Newline));
			Pending.RemoveAt(0, Newline + 1);
			return true;
		}
		if (!Socket || !Socket->Wait(ESocketWaitConditions::WaitForRead, FTimespan::FromMilliseconds(100)))
		{
			continue;
		}
		uint8 Buffer[4096];
		int32 Read = 0;
		if (!Socket->Recv(Buffer, sizeof(Buffer), Read) || Read <= 0)
		{
			return false;
		}
		Pending.Append(Buffer, Read);
	}
	return false;
}

void UForjiaBotBridge::Send(const FString& Line)
{
	FTCHARToUTF8 Utf8(*(Line + TEXT("\n")));
	int32 Sent = 0;
	Socket->Send(reinterpret_cast<const uint8*>(Utf8.Get()), Utf8.Length(), Sent);
}

void UForjiaBotBridge::Fail(const FString& Message)
{
	UE_LOG(LogTemp, Error, TEXT("forjia bot bridge: %s"), *Message);
	if (Socket)
	{
		Socket->Close();
		Socket = nullptr;
	}
	FPlatformMisc::RequestExit(false);
}
#else
void UForjiaBotBridge::Tick(float DeltaTime) {}
#endif

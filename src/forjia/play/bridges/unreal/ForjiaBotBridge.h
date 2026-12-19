// forjia's bot bridge for Unreal Engine 5 (Enhanced Input). Installed by `forjia play bridge
// --engine unreal` into Source/<GameModule>/ForjiaBot/. Compiled out of Shipping builds.
//
// Start the game with:  <Map> -ForjiaBot=HOST:PORT:TOKEN
// One actor implements IForjiaBotHooks and returns JSON text: GetForjiaState() flat keys
// ("player.position": [x, y, z], "level.complete", "player.dead", "dialogue.open", ...),
// GetForjiaTargets() target id -> [x, y, z], GetForjiaEvents() the events since the last call.
// Controls are Input Action asset paths ("/Game/Input/IA_Jump.IA_Jump"); the bridge injects
// them through the Enhanced Input subsystem, so the game's own triggers and modifiers apply.
// The game module needs "Sockets", "Networking", "Json" and "EnhancedInput" in its Build.cs.
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Tickable.h"
#include "UObject/Interface.h"
#include "ForjiaBotBridge.generated.h"

UINTERFACE(BlueprintType)
class UForjiaBotHooks : public UInterface
{
	GENERATED_BODY()
};

class IForjiaBotHooks
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category = "Forjia Bot")
	FString GetForjiaState();
	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category = "Forjia Bot")
	FString GetForjiaTargets();
	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category = "Forjia Bot")
	FString GetForjiaEvents();
};

UCLASS()
class UForjiaBotBridge : public UGameInstanceSubsystem, public FTickableGameObject
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual bool IsTickable() const override { return Socket != nullptr; }
	virtual ETickableTickType GetTickableTickType() const override { return ETickableTickType::Conditional; }

private:
	bool Connect(const FString& Address);
	bool NextCommand();
	void Reply();
	void Inject();
	bool ReadLine(FString& Line);
	void Send(const FString& Line);
	void Fail(const FString& Message);

	class FSocket* Socket = nullptr;
	TArray<uint8> Pending;
	TMap<FString, float> Held;
	TMap<FString, FVector2D> Axes;
	FString CapturePath;
	int64 TickNumber = 0;
	int32 FramesLeft = 0;
	int64 Frames = 0;
	int32 Fps = 60;
};

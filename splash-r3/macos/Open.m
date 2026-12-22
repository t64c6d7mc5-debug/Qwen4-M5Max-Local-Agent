#import <Cocoa/Cocoa.h>
@interface Agent : NSObject<NSApplicationDelegate>
@property NSTask *task;
@end
@implementation Agent
- (void)applicationDidFinishLaunching:(NSNotification*)n {
    NSString *dir = [NSHomeDirectory() stringByAppendingPathComponent:@"Library/Application Support/Qwen4 Splash R2"];
    NSString *script = [[NSBundle mainBundle] objectForInfoDictionaryKey:@"R2Action"];
    self.task = [NSTask new];
    self.task.executableURL = [NSURL fileURLWithPath:@"/usr/bin/python3"];
    self.task.currentDirectoryURL = [NSURL fileURLWithPath:dir];
    self.task.arguments = @[[dir stringByAppendingPathComponent:script]];
    self.task.terminationHandler = ^(NSTask *t) {
        dispatch_async(dispatch_get_main_queue(), ^{
            if (t.terminationStatus != 0) {
                NSAlert *a = [NSAlert new]; a.messageText = @"千问4 · 未能完成操作";
                a.informativeText = @"请检查其他推理服务是否仍在使用模型。可在「千问4 · 性能监控」查看状态与日志。";
                [a runModal];
            }
            [NSApp terminate:nil];
        });
    };
    NSError *e=nil;
    if (![self.task launchAndReturnError:&e]) { [NSApp presentError:e]; [NSApp terminate:nil]; }
}
- (BOOL)applicationShouldHandleReopen:(NSApplication*)app hasVisibleWindows:(BOOL)flag {
   if ([self.task isRunning] && [self.task.arguments[0] hasSuffix:@"desktop2.py"]) kill(self.task.processIdentifier,SIGUSR1);
   return YES;
}
- (NSApplicationTerminateReply)applicationShouldTerminate:(NSApplication*)app {
   if ([self.task isRunning]) { [self.task terminate];return NSTerminateCancel; }
   return NSTerminateNow;
}
@end
int main(int argc,char **argv) { @autoreleasepool {NSApplication *app=[NSApplication sharedApplication]; Agent *agent=[Agent new];app.delegate=agent;[app run];}return 0;}

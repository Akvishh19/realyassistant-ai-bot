-- ============================================
-- RealtyAssistantDB - Complete SQL Server Setup
-- PDF Task 1 Compliance - NO ICONS, ONLY TEXT
-- Server: LAPPY\SQLEXPRESS
-- ============================================

-- First, drop database if exists
USE master;
GO
ALTER DATABASE RealtyAssistantDB SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
GO
DROP DATABASE IF EXISTS RealtyAssistantDB;
GO

-- Create Database
CREATE DATABASE RealtyAssistantDB;
GO

USE RealtyAssistantDB;
GO

PRINT 'Database RealtyAssistantDB created successfully';
GO

-- ============================================
-- Table 1: Leads (PDF Point 1)
-- ============================================
CREATE TABLE Leads (
    LeadID INT IDENTITY(1,1) PRIMARY KEY,
    Name NVARCHAR(100) NOT NULL,
    Phone NVARCHAR(20) NOT NULL,
    Email NVARCHAR(100),
    LeadStatus NVARCHAR(20) DEFAULT 'New',
    CreatedAt DATETIME DEFAULT GETDATE()
);
GO

PRINT 'Leads table created';
GO

-- ============================================
-- Table 2: Conversations
-- ============================================
CREATE TABLE Conversations (
    ConversationID INT IDENTITY(1,1) PRIMARY KEY,
    LeadID INT,
    StartedAt DATETIME DEFAULT GETDATE(),
    EndedAt DATETIME NULL,
    CONSTRAINT FK_Conversations_Lead FOREIGN KEY (LeadID) REFERENCES Leads(LeadID) ON DELETE CASCADE
);
GO

PRINT 'Conversations table created';
GO

-- ============================================
-- Table 3: Messages (PDF Point 6 - Transcripts)
-- ============================================
CREATE TABLE Messages (
    MessageID INT IDENTITY(1,1) PRIMARY KEY,
    ConversationID INT,
    Sender NVARCHAR(20) CHECK (Sender IN ('Bot', 'User')),
    Message NVARCHAR(MAX),
    Timestamp DATETIME DEFAULT GETDATE(),
    CONSTRAINT FK_Messages_Conversation FOREIGN KEY (ConversationID) REFERENCES Conversations(ConversationID) ON DELETE CASCADE
);
GO

PRINT 'Messages table created';
GO

-- ============================================
-- Table 4: QualificationResults (PDF Points 3,4,5,6)
-- ============================================
CREATE TABLE QualificationResults (
    ResultID INT IDENTITY(1,1) PRIMARY KEY,
    ConversationID INT,
    LeadID INT,

    -- PDF Point 3a: Confirmed contact name
    ConfirmedName NVARCHAR(100),

    -- PDF Point 3b: Location
    Location NVARCHAR(200),

    -- PDF Point 3c: Property Type
    PropertyType NVARCHAR(20),

    -- PDF Point 3d: Topology
    Topology NVARCHAR(50),

    -- PDF Point 3e: Budget
    BudgetMin DECIMAL(18,2),
    BudgetMax DECIMAL(18,2),
    BudgetRaw NVARCHAR(100),

    -- PDF Point 3f: Consent
    ConsentForRep BIT DEFAULT 0,

    -- PDF Point 4: Property count
    PropertiesFound INT DEFAULT 0,

    -- PDF Point 5: Qualification decision
    IsQualified BIT,
    FinalDecision NVARCHAR(20),
    QualificationReason NVARCHAR(MAX),

    -- PDF Point 6: JSON Summary
    JSONSummary NVARCHAR(MAX),

    CreatedAt DATETIME DEFAULT GETDATE(),

    CONSTRAINT FK_Qualification_Conversation FOREIGN KEY (ConversationID) REFERENCES Conversations(ConversationID) ON DELETE CASCADE,
    CONSTRAINT FK_Qualification_Lead FOREIGN KEY (LeadID) REFERENCES Leads(LeadID)
);
GO

PRINT 'QualificationResults table created';
GO

-- ============================================
-- Indexes for Performance
-- ============================================
CREATE INDEX IX_Leads_Phone ON Leads(Phone);
CREATE INDEX IX_Leads_Status ON Leads(LeadStatus);
CREATE INDEX IX_Conversations_LeadID ON Conversations(LeadID);
CREATE INDEX IX_Messages_ConversationID ON Messages(ConversationID);
CREATE INDEX IX_Qualification_LeadID ON QualificationResults(LeadID);
GO

PRINT 'Indexes created';
GO

-- ============================================
-- Insert Sample Data
-- ============================================
PRINT 'Inserting sample data...';

-- Insert leads
INSERT INTO Leads (Name, Phone, Email, LeadStatus) VALUES
('Rahul Sharma', '9876543210', 'rahul.sharma@email.com', 'New'),
('Priya Patel', '9876543211', 'priya.patel@email.com', 'New'),
('Amit Kumar', '9876543212', 'amit.kumar@email.com', 'New'),
('Neha Singh', '9876543213', 'neha.singh@email.com', 'New');
GO

-- Insert conversations
INSERT INTO Conversations (LeadID) VALUES (1), (2), (3), (4);
GO

-- Insert messages for Rahul
INSERT INTO Messages (ConversationID, Sender, Message, Timestamp) VALUES
(1, 'Bot', 'Hello - this is RealtyAssistant calling about the enquiry you submitted. Am I speaking with Rahul Sharma?', DATEADD(minute, -15, GETDATE())),
(1, 'User', 'Yes, this is Rahul', DATEADD(minute, -14, GETDATE())),
(1, 'Bot', 'Which location are you searching in?', DATEADD(minute, -13, GETDATE())),
(1, 'User', 'Mumbai', DATEADD(minute, -12, GETDATE())),
(1, 'Bot', 'Residential or Commercial?', DATEADD(minute, -11, GETDATE())),
(1, 'User', 'Residential', DATEADD(minute, -10, GETDATE())),
(1, 'Bot', 'Which BHK: 1, 2, 3, or 4?', DATEADD(minute, -9, GETDATE())),
(1, 'User', '2BHK', DATEADD(minute, -8, GETDATE())),
(1, 'Bot', 'What is your budget?', DATEADD(minute, -7, GETDATE())),
(1, 'User', '1 crore', DATEADD(minute, -6, GETDATE())),
(1, 'Bot', 'Would you like a sales representative to call you to discuss? (Yes/No)', DATEADD(minute, -5, GETDATE())),
(1, 'User', 'Yes', DATEADD(minute, -4, GETDATE()));
GO

-- Insert qualification for Rahul
INSERT INTO QualificationResults (
    ConversationID, LeadID, ConfirmedName, Location, PropertyType, Topology,
    BudgetRaw, BudgetMin, BudgetMax, ConsentForRep, PropertiesFound,
    IsQualified, FinalDecision, QualificationReason, JSONSummary
) VALUES (
    1, 1, 'Rahul Sharma', 'Mumbai', 'Residential', '2BHK',
    '1 crore', 10000000, 12000000, 1, 15,
    1, 'Qualified', 'Found 15 properties in Mumbai with budget 1 crore. All criteria met.',
    '{"lead_id":1,"name":"Rahul Sharma","location":"Mumbai","property_type":"Residential","topology":"2BHK","budget":"1 crore","properties_found":15,"qualified":true,"decision":"Qualified"}'
);
GO

-- Insert messages for Priya
INSERT INTO Messages (ConversationID, Sender, Message, Timestamp) VALUES
(2, 'Bot', 'Hello - this is RealtyAssistant calling about the enquiry you submitted. Am I speaking with Priya Patel?', DATEADD(minute, -20, GETDATE())),
(2, 'User', 'Yes, speaking', DATEADD(minute, -19, GETDATE())),
(2, 'Bot', 'Which location are you searching in?', DATEADD(minute, -18, GETDATE())),
(2, 'User', 'Delhi', DATEADD(minute, -17, GETDATE())),
(2, 'Bot', 'Residential or Commercial?', DATEADD(minute, -16, GETDATE())),
(2, 'User', 'Commercial', DATEADD(minute, -15, GETDATE())),
(2, 'Bot', 'Shops, Offices, or Commercial Plot?', DATEADD(minute, -14, GETDATE())),
(2, 'User', 'Shop', DATEADD(minute, -13, GETDATE())),
(2, 'Bot', 'What is your budget?', DATEADD(minute, -12, GETDATE())),
(2, 'User', '50 lakhs', DATEADD(minute, -11, GETDATE())),
(2, 'Bot', 'Would you like a sales representative to call you?', DATEADD(minute, -10, GETDATE())),
(2, 'User', 'Yes', DATEADD(minute, -9, GETDATE()));
GO

-- Insert qualification for Priya
INSERT INTO QualificationResults (
    ConversationID, LeadID, ConfirmedName, Location, PropertyType, Topology,
    BudgetRaw, BudgetMin, BudgetMax, ConsentForRep, PropertiesFound,
    IsQualified, FinalDecision, QualificationReason, JSONSummary
) VALUES (
    2, 2, 'Priya Patel', 'Delhi', 'Commercial', 'Shop',
    '50 lakhs', 5000000, 6000000, 1, 8,
    1, 'Qualified', 'Found 8 commercial shops in Delhi. Meets all criteria.',
    '{"lead_id":2,"name":"Priya Patel","location":"Delhi","property_type":"Commercial","topology":"Shop","budget":"50 lakhs","properties_found":8,"qualified":true,"decision":"Qualified"}'
);
GO

-- ============================================
-- Verify Data
-- ============================================
PRINT '';
PRINT 'VERIFICATION REPORT';
PRINT '-------------------';

SELECT 'Leads' as TableName, COUNT(*) as RecordCount FROM Leads
UNION ALL
SELECT 'Conversations', COUNT(*) FROM Conversations
UNION ALL
SELECT 'Messages', COUNT(*) FROM Messages
UNION ALL
SELECT 'QualificationResults', COUNT(*) FROM QualificationResults;

PRINT '';
PRINT 'DATABASE SETUP COMPLETE!';
PRINT 'Database: RealtyAssistantDB';
PRINT 'Server: LAPPY\SQLEXPRESS';
GO
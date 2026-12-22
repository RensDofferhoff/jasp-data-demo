import QtQuick
import JASP.Module

Description
{
	name		: "jaspDataDemoNeo"
	title		: qsTr("Data Lab (NEO)")
	description	: qsTr("Generate datasets, attach model columns, and join multiple datasets")
	version		: "0.1.0"
	author		: "JASP Team"
	maintainer	: "JASP Team <info@jasp-stats.org>"
	website		: "jasp-stats.org"
	license		: "GPL (>= 2)"
	icon		: "data-demo.svg"
	hasWrappers	: false

	GroupTitle
	{
		title:	qsTr("Generate & Transform")
		icon:	"data-demo.svg"
	}
	Analysis
	{
		title:			qsTr("Simulate Dataset")
		func:			"SimulateDataset"
		requiresData:	false
	}
	Analysis
	{
		title:			qsTr("Linear Fit & Residuals")
		func:			"LinearResiduals"
	}

	Separator{}

	GroupTitle
	{
		title:	qsTr("Multi-Dataset")
		icon:	"data-demo.svg"
	}
	Analysis
	{
		title:	qsTr("Join Datasets")
		func:	"JoinDatasets"
		datasetInputs: [
			{ name: "left",  label: qsTr("Left dataset"),  allColumns: true },
			{ name: "right", label: qsTr("Right dataset"), allColumns: true }
		]
	}

	Separator{}

	GroupTitle
	{
		title:	qsTr("Custom Plotting")
		icon:	"data-demo.svg"
	}
	Analysis
	{
		title:			qsTr("Custom Plot Recipes")
		func:			"CustomPlotsDemo"
		requiresData:	false
	}
}
